import importlib.util
import shutil
import subprocess
import io
import os
import urllib.error
import urllib.request
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tests import aislamiento_telegram  # noqa: F401


SPEC = importlib.util.spec_from_file_location(
    "gateway", Path(__file__).resolve().parents[1] / "skills/telegram_gateway/gateway.py"
)
gateway = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gateway)
motor = gateway.motor

AUTORIZADOS = {"12345", "67890"}


class GatewayTests(unittest.TestCase):
    """Proyecto con una tarea T-ADV-0002 en v0.1 en curso, en un repositorio git."""

    @classmethod
    def setUpClass(cls):
        cls._tpl_dir = tempfile.TemporaryDirectory()
        cls._tpl_root = Path(cls._tpl_dir.name) / "tpl"
        cls._tpl_root.mkdir()
        for args in (("init", "-qb", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t")):
            subprocess.run(["git", *args], cwd=cls._tpl_root, check=True, capture_output=True, text=True)
        (cls._tpl_root / "task_config.yaml").write_text("prefix: ADV\n", encoding="utf-8")
        tarea = cls._tpl_root / "docs/plan/tasks/T-ADV-0002-vista.md"
        tarea.parent.mkdir(parents=True)
        tarea.write_text(
            '---\nid: T-ADV-0002\ntitle: "Vista"\nversion: v0.1.0\nstatus: in_progress\ndepende_de: []\n---\n',
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "."], cwd=cls._tpl_root, check=True, capture_output=True, text=True)
        subprocess.run(
            ["git", "commit", "-q", "-m", "base"], cwd=cls._tpl_root, check=True, capture_output=True, text=True
        )

    @classmethod
    def tearDownClass(cls):
        cls._tpl_dir.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        shutil.copytree(self._tpl_root, self.root, dirs_exist_ok=True)
        self.excluir = patch.object(motor, "excluir")
        self.excluir.start()

    def tearDown(self):
        self.excluir.stop()
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def responder(self, texto, usuario="12345"):
        return gateway.responder(self.root, usuario, texto, AUTORIZADOS)

    def backlog(self):
        return sorted(p.name for p in (self.root / "docs/plan").rglob("*.md"))

    def test_unauthorized_users_get_nothing_and_change_nothing(self):
        antes = self.backlog()
        for texto in ("/estado", "/tarea Intento", "/bug Falso", "/ayuda"):
            with self.subTest(texto=texto):
                self.assertIsNone(self.responder(texto, usuario="99999"))
        self.assertEqual(self.backlog(), antes)
        self.assertFalse((self.root / motor.BUZON).exists())

    def test_decision_compartida_por_chat_y_telegram_solo_para_la_excepcion_solicitada(self):
        iid = "T-ADV-0002"
        args = ["--root", str(self.root), "--aprobacion", iid, "reasignar de v0.1 a v0.2"]
        ficha = motor.fichero_de(self.root, iid)
        anterior = ficha.read_bytes()
        with patch.dict(os.environ, ORQUESTAR_PASO=""), patch.object(motor, "avisar") as aviso:
            self.assertEqual(motor.main(args), 1)
            self.assertEqual(motor.main(args), 1)
            aviso.assert_called_once()
            self.assertIn("Q-0001", aviso.call_args.args[2])
            self.assertIsNone(self.responder("/responder Q-0001 sí", "99999"))
            self.assertIn("reasignar", self.responder("/preguntas"))
            self.assertIn("aprobada", self.responder("/responder Q-0001 Sí"))
            self.assertEqual(motor.main(args), 0)
            self.assertIn("aprobada", motor.responder_pregunta(self.root, "cli", "Q-0001 no"))
            self.assertEqual(motor.main([*args[:-1], "reasignar de v0.1 a v0.3"]), 1)
        self.assertIn("Q-0002", self.responder("/preguntas"))
        self.assertIsNone(motor.intervencion.pendiente_para(self.root, iid))
        self.assertEqual(ficha.read_bytes(), anterior)

    def test_reasignar_otra_vez_tras_la_vuelta_requiere_otra_decision(self):
        args = ["--root", str(self.root), "--aprobacion", "T-ADV-0002"]
        ida = [*args, "reasignar de v1.4 a v1.5"]
        vuelta = [*args, "reasignar de v1.5 a v1.4"]
        with patch.dict(os.environ, ORQUESTAR_PASO=""), patch.object(motor, "avisar"):
            self.assertEqual(motor.main([*ida, "--decision", "sí"]), 0)
            self.assertEqual(motor.main(ida), 0)
            self.assertEqual(motor.main(vuelta), 1)
            self.assertIn("aprobada", self.responder("/responder Q-0002 sí"))
            self.assertEqual(motor.main(vuelta), 0)
            self.assertEqual(motor.main(ida), 1)
            self.assertIn("Q-0003", self.responder("/preguntas"))
            self.responder("/responder Q-0001 sí")
            self.assertEqual(motor.main([*ida, "--decision", "no"]), 1)
            self.assertEqual(motor.main(ida), 1)
            self.assertNotIn("Q-0003", self.responder("/preguntas"))
            self.assertEqual(motor.main([*vuelta, "--decision", "no"]), 1)
            self.assertEqual(motor.main(vuelta), 1)

    def test_error_de_lectura_conserva_la_pregunta_y_su_destino(self):
        registro = self.root / motor.intervencion.ARCHIVO
        args = ["--root", str(self.root), "--aprobacion"]
        with patch.dict(os.environ, ORQUESTAR_PASO=""), patch.object(motor, "avisar"):
            self.assertEqual(motor.main([*args, "v1.4", "abrir"]), 1)
            original = registro.read_bytes()
            cierre = [*args, "v1.5", "cerrar y publicar"]
            with (
                patch.object(Path, "read_text", side_effect=OSError("lectura fallida")),
                patch("sys.stderr", new_callable=io.StringIO) as error,
            ):
                self.assertNotEqual(motor.main(cierre), 0)
                self.assertIn(registro.name, error.getvalue())
                self.assertIn(registro.name, self.responder("/responder Q-0001 sí"))
            self.assertEqual(registro.read_bytes(), original)
            self.assertEqual(motor.main(cierre), 1)
            respuesta = self.responder("/responder Q-0001 sí")
            self.assertIn("abrir", respuesta)
            self.assertIn("v1.4", respuesta)
            self.assertEqual(motor.main(cierre), 1)
            self.assertIn("Q-0002", self.responder("/preguntas"))

    def test_registro_invalido_no_se_sobrescribe_ni_autoriza(self):
        registro = self.root / motor.intervencion.ARCHIVO
        for datos in (b"{", b"{}", b"[null]", b"[{}]", b"\xff"):
            with self.subTest(datos=datos), patch("sys.stderr", new_callable=io.StringIO) as error:
                registro.write_bytes(datos)
                self.assertNotEqual(
                    motor.main(["--root", str(self.root), "--aprobacion", "v1.4", "abrir", "--decision", "sí"]), 0
                )
                self.assertIn(registro.name, error.getvalue())
                self.assertEqual(registro.read_bytes(), datos)

    def test_lanzar_muestra_la_misma_denegacion_que_estado(self):
        motor.intervencion.aprobacion(self.root, "v1.4", "abrir", "no")
        with (
            patch.object(motor, "estado", return_value=("PASO", "start-version", "v1.4")),
            patch.object(motor, "en_fondo"),
        ):
            for comando in ("/estado", "/lanzar"):
                mensaje = self.responder(comando)
                self.assertIn("PARAR", mensaje)
                self.assertIn("Q-0001", mensaje)
                self.assertIn("denegada", mensaje)
                self.assertNotIn("PASO start-version", mensaje)

    def test_confirmacion_de_cierre_comparte_la_aprobacion_del_chat(self):
        cierre = motor.cargar_cierre_version()
        with (
            patch.object(motor, "cargar_cierre_version", return_value=cierre),
            patch.object(cierre, "validar", return_value=("release/v0.1", "v0.1.0", {})),
            patch.object(cierre, "publicar") as publicar,
            patch.object(cierre, "_avisos_fichas", return_value=""),
            patch.object(motor, "backlog", return_value=[]),
        ):
            self.assertIn("Q-0001", self.responder("/cerrar v0.1"))
            self.assertIn("cerrar y publicar", motor.intervencion.consulta(self.root))
            publicar.assert_not_called()
            self.assertIn("denegada", motor.responder_pregunta(self.root, "cli", "Q-0001 no"))
            self.assertIn("denegada", self.responder("/cerrar v0.1 confirmo"))
            publicar.assert_not_called()
            motor.intervencion.aprobacion(self.root, "v0.1", "cerrar y publicar", renovar=True)
            self.assertIn("publicada", self.responder("/cerrar v0.1 confirmo"))
            publicar.assert_called_once()
        self.assertNotIn("Q-0002", self.responder("/preguntas"))
        self.assertIn("aprobada", motor.responder_pregunta(self.root, "cli", "Q-0002 no"))

    def test_task_without_loop_is_registered_now_without_version(self):
        respuesta = self.responder("/tarea Exportar informe")
        rama, commit = self.git("branch", "--show-current").strip(), self.git("rev-parse", "HEAD").strip()
        self.assertEqual(
            respuesta,
            motor.firmar(f"Registrada T-ADV-0003 · {rama} · {commit}: Exportar informe (backlog, sin versión)."),
        )
        fm = motor.frontmatter(self.root / "docs/plan/tasks/T-ADV-0003-exportar-informe.md")
        self.assertEqual((fm["status"], fm["version"]), ("backlog", ""))
        self.assertIn("T-ADV-0003", self.git("log", "-1", "--format=%s"))

    def test_git_fallido_conserva_solicitud_y_reintento_no_duplica_el_commit(self):
        self.git("config", "commit.gpgsign", "true")
        self.git("config", "gpg.format", "openpgp")
        self.git("config", "gpg.program", "adevv-firmante-inexistente")
        antes = self.git("rev-parse", "HEAD")

        respuesta = self.responder("/bug Fallo pendiente")
        self.assertIn("Alta pendiente en el buzón", respuesta)
        self.assertIn("git commit", respuesta)
        self.assertNotIn("Registrada", respuesta)
        self.assertEqual(self.git("rev-parse", "HEAD"), antes)
        self.assertIsNone(motor.fichero_de(self.root, "B-ADV-0001"))
        buzon = self.root / motor.BUZON
        solicitud_persistida = buzon.read_bytes()

        self.git("config", "commit.gpgsign", "false")
        hechos, errores = motor.ingerir(self.root)
        self.assertFalse(errores)
        ((alta, _, _),) = hechos.values()
        self.assertEqual(alta.hash, self.git("rev-parse", "HEAD").strip())
        self.assertFalse(buzon.exists())

        buzon.write_bytes(solicitud_persistida)
        self.assertEqual(motor.ingerir(self.root), (hechos, {}))
        self.assertEqual(alta.hash, self.git("rev-parse", "HEAD").strip())
        self.assertFalse(buzon.exists())

    def test_bug_without_loop_is_registered_now(self):
        self.assertIn("B-ADV-0001", self.responder("/bug@AdevvBot El login falla"))
        self.assertTrue((self.root / "docs/plan/bugs/B-ADV-0001-el-login-falla.md").exists())

    def test_with_loop_running_only_the_inbox_is_written(self):
        (self.root / motor.PID).write_text(str(os.getpid()), encoding="utf-8")
        antes = self.backlog()
        with patch.object(motor, "pid_vivo", return_value=True):
            self.assertIn("Apuntado", self.responder("/tarea Exportar informe"))
        self.assertEqual(self.backlog(), antes)
        self.assertIn("Exportar informe", (self.root / motor.BUZON).read_text(encoding="utf-8"))

    def test_empty_title_asks_for_usage(self):
        self.assertEqual(self.responder("/tarea"), motor.firmar("Uso: /tarea <título>"))
        self.assertFalse((self.root / motor.BUZON).exists())

    def test_status_summarizes_loop_version_and_backlog(self):
        (self.root / motor.PID).write_text(str(os.getpid()), encoding="utf-8")
        motor.apuntar(self.root, "bug", "Pendiente", "12345")
        with patch.object(motor, "pid_vivo", return_value=True), patch.object(motor, "git", return_value=""):
            texto = self.responder("/status")
        self.assertIn("bucle en marcha", texto)
        self.assertIn("v0.1.0:* 0/1 tareas cerradas, 0/0 bugs cerrados · en curso T-ADV-0002", texto)
        self.assertIn("Por registrar:* 1", texto)

    def test_status_separates_tasks_and_bugs_and_groups_by_vkey(self):
        """B-ADV-0028: /estado distingue tareas y bugs y agrupa variantes de version por vkey."""
        t1 = self.root / "docs/plan/tasks/T-ADV-0001-base.md"
        t1.write_text(
            '---\nid: T-ADV-0001\ntitle: "Base"\nversion: v0.1.0\nstatus: completed\ndepende_de: []\n---\n',
            encoding="utf-8",
        )
        b1 = self.root / "docs/plan/bugs/B-ADV-0001-fallo-corto.md"
        b1.parent.mkdir(parents=True, exist_ok=True)
        b1.write_text(
            '---\nid: B-ADV-0001\ntitle: "Fallo corto"\nversion: v0.1\nstatus: completed\n---\n', encoding="utf-8"
        )
        b2 = self.root / "docs/plan/bugs/B-ADV-0002-bloqueado.md"
        b2.write_text(
            '---\nid: B-ADV-0002\ntitle: "Bloqueado"\nversion: v0.1.0\nstatus: blocked\n---\n', encoding="utf-8"
        )
        tc = self.root / "docs/plan/tasks/T-ADV-0003-cancelada.md"
        tc.write_text(
            '---\nid: T-ADV-0003\ntitle: "Cancelada"\nversion: v0.1.0\nstatus: cancelled\n---\n', encoding="utf-8"
        )
        with patch.object(motor, "pid_vivo", return_value=True), patch.object(motor, "git", return_value=""):
            texto = self.responder("/estado")
        self.assertIn(
            "*v0.1.0:* 1/2 tareas cerradas, 1/2 bugs cerrados · en curso T-ADV-0002 · bloqueadas B-ADV-0002", texto
        )

    def test_unauthorized_other_messages_are_ignored(self):
        self.assertIsNone(self.responder("hola", usuario="99999"))

    def test_free_conversation_invokes_model_and_saves_session(self):
        with patch.object(gateway, "invocar", return_value=(0, "sess-101", "Hola, soy el asistente.")) as inv:
            resp = self.responder("Hola, ¿qué hace este proyecto?")
        self.assertEqual(resp, motor.firmar("Hola, soy el asistente.", extra="claude/predeterminado"))
        self.assertEqual(inv.call_count, 1)
        self.assertIsNone(inv.call_args.kwargs["sesion"])
        sesiones_file = self.root / getattr(motor, "TELEGRAM_SESIONES", "orquestar_telegram.json")
        self.assertTrue(sesiones_file.exists())
        self.assertEqual(gateway.obtener_sesion(self.root, "12345", "claude"), "sess-101")

    def test_conversation_coexistence_with_telegram_false_inherits_atenea(self):
        cfg = {
            "atenea": {"harness": "codex", "model": "model-atenea"},
            "telegram": False,
        }
        with (
            patch.object(motor, "config", return_value=cfg),
            patch.object(gateway, "invocar", return_value=(0, "sess-tg", "Respuesta")) as inv,
        ):
            resp = self.responder("Hola")
        self.assertEqual(resp, motor.firmar("Respuesta", extra="codex/model-atenea"))
        inv.assert_called_once()
        cfg_usada = inv.call_args.args[2] if len(inv.call_args.args) > 2 else inv.call_args.kwargs.get("cfg")
        self.assertEqual(cfg_usada.get("harness"), "codex")
        self.assertEqual(cfg_usada.get("model"), "model-atenea")

    def test_conversation_coexistence_with_telegram_events_dict_inherits_atenea(self):
        cfg = {
            "atenea": {"harness": "codex", "model": "model-atenea", "effort": "high"},
            "telegram": {"eventos": ["version"], "model": "model-overridden"},
        }
        with (
            patch.object(motor, "config", return_value=cfg),
            patch.object(gateway, "invocar", return_value=(0, "sess-tg", "Respuesta")) as inv,
        ):
            resp = self.responder("Hola")
        self.assertEqual(resp, motor.firmar("Respuesta", extra="codex/model-overridden"))
        inv.assert_called_once()
        cfg_usada = inv.call_args.args[2] if len(inv.call_args.args) > 2 else inv.call_args.kwargs.get("cfg")
        self.assertEqual(cfg_usada.get("harness"), "codex")
        self.assertEqual(cfg_usada.get("model"), "model-overridden")
        self.assertEqual(cfg_usada.get("effort"), "high")

    def test_conversation_reuses_existing_session(self):
        gateway.guardar_sesion(self.root, "12345", "claude", "sess-existente")
        with patch.object(gateway, "invocar", return_value=(0, "sess-renovada", "Respuesta continua.")) as inv:
            resp = self.responder("Siguiente duda")
        self.assertEqual(resp, motor.firmar("Respuesta continua.", extra="claude/predeterminado"))
        inv.assert_called_once()
        self.assertEqual(inv.call_args.kwargs["sesion"], "sess-existente")
        self.assertEqual(gateway.obtener_sesion(self.root, "12345", "claude"), "sess-renovada")

    def test_conversation_fallback_to_new_session_on_resume_failure(self):
        gateway.guardar_sesion(self.root, "12345", "claude", "sess-invalida")
        with patch.object(
            gateway,
            "invocar",
            side_effect=[(1, None, "error al reanudar"), (0, "sess-nueva", "Respuesta en sesion nueva.")],
        ) as inv:
            resp = self.responder("Pregunta tras fallo")
        self.assertEqual(resp, motor.firmar("Respuesta en sesion nueva.", extra="claude/predeterminado"))
        self.assertEqual(inv.call_count, 2)
        self.assertEqual(inv.call_args_list[0].kwargs["sesion"], "sess-invalida")
        self.assertIsNone(inv.call_args_list[1].kwargs["sesion"])
        self.assertEqual(gateway.obtener_sesion(self.root, "12345", "claude"), "sess-nueva")

    def test_nuevo_and_reset_clears_session_and_confirms(self):
        gateway.guardar_sesion(self.root, "12345", "claude", "sess-a-borrar")
        gateway.guardar_sesion(self.root, "67890", "claude", "sess-otra")
        resp_nuevo = self.responder("/nuevo")
        self.assertIn("reiniciado", resp_nuevo.lower())
        self.assertIsNone(gateway.obtener_sesion(self.root, "12345", "claude"))
        self.assertEqual(gateway.obtener_sesion(self.root, "67890", "claude"), "sess-otra")

        gateway.guardar_sesion(self.root, "12345", "claude", "sess-2")
        resp_reset = self.responder("/reset")
        self.assertIn("reiniciado", resp_reset.lower())
        self.assertIsNone(gateway.obtener_sesion(self.root, "12345", "claude"))

    def test_prompt_includes_safety_notice_when_loop_is_running(self):
        prompt_sin_bucle = gateway.construir_prompt(self.root, "Hola")
        self.assertNotIn("no debes modificar ni commitear", prompt_sin_bucle.lower())

        (self.root / motor.PID).write_text("1234", encoding="utf-8")
        prompt_con_bucle = gateway.construir_prompt(self.root, "Hola")
        self.assertIn("orquestar.pid", prompt_con_bucle)
        self.assertIn("no debes modificar ni commitear", prompt_con_bucle.lower())
        self.assertIn("apuntar", prompt_con_bucle.lower())

        with patch.object(gateway, "invocar", return_value=(0, "sess-pid", "Respuesta segura")) as inv:
            self.responder("¿Qué puedes hacer?")
        inv.assert_called_once()
        prompt_enviado = inv.call_args.args[1] if len(inv.call_args.args) > 1 else inv.call_args.kwargs.get("prompt")
        self.assertIn("orquestar.pid", prompt_enviado)

    def test_help_documents_nuevo_and_free_conversation(self):
        ayuda = self.responder("/ayuda")
        self.assertIn("/nuevo", ayuda)
        self.assertIn("asistente", ayuda.lower())
        start = self.responder("/start")
        self.assertEqual(start, ayuda)

    def test_polling_answers_in_the_chat_and_survives_a_failing_message(self):
        updates = [
            {"update_id": 1, "message": {"from": {"id": 12345}, "chat": {"id": 555}, "text": "/estado"}},
            {"update_id": 2, "message": {"from": {"id": 99999}, "chat": {"id": 556}, "text": "/estado"}},
            {"update_id": 3, "message": {"from": {"id": 12345}, "chat": {"id": 555}, "text": "/ayuda"}},
        ]
        with (
            patch.object(gateway, "actualizaciones", return_value=updates) as act,
            patch.object(gateway, "responder", side_effect=[RuntimeError("x"), None, "ayuda"]),
            patch.object(motor, "enviar") as enviar,
        ):
            gateway.escuchar(self.root, "tok", AUTORIZADOS, vueltas=1)
        act.assert_called_once_with("tok", None)
        self.assertEqual(
            [c.args[1:3] for c in enviar.call_args_list],
            [
                (555, motor.firmar("No he podido procesarlo (RuntimeError: x); mira el log del gateway.")),
                (555, "ayuda"),
            ],
        )

    def test_credenciales_reads_from_env_file(self):
        env_file = self.root / ".env"
        env_file.write_text(
            'TELEGRAM_BOT_TOKEN=token_archivo\nTELEGRAM_ALLOWED_USER_IDS="111, 222"\n', encoding="utf-8"
        )
        tok, usr = motor.credenciales(self.root)
        self.assertEqual(tok, "token_archivo")
        self.assertEqual(usr, ["111", "222"])

    def test_credenciales_falls_back_to_os_environ(self):
        with patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "token_env", "TELEGRAM_ALLOWED_USER_IDS": "333, 444"}):
            tok, usr = motor.credenciales(self.root)
            self.assertEqual(tok, "token_env")
            self.assertEqual(usr, ["333", "444"])

    def test_credenciales_env_file_takes_precedence(self):
        env_file = self.root / ".env"
        env_file.write_text("TELEGRAM_BOT_TOKEN=token_local\n", encoding="utf-8")
        with patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "token_global", "TELEGRAM_ALLOWED_USER_IDS": "555"}):
            tok, usr = motor.credenciales(self.root)
            self.assertEqual(tok, "token_local")
            self.assertEqual(usr, ["555"])

    def test_actualizaciones_409_conflict_logs_and_raises(self):
        err = urllib.error.HTTPError("https://api.telegram.org", 409, "Conflict", {}, io.BytesIO(b"{}"))
        with (
            patch("urllib.request.urlopen", side_effect=err),
            patch("time.sleep"),
            patch("builtins.print") as mock_print,
        ):
            with self.assertRaises(urllib.error.HTTPError):
                gateway.actualizaciones("fake_token", espera=1)
            mock_print.assert_called_with(
                "[gateway] conflicto 409 en Telegram: otra instancia está escuchando con el mismo token", flush=True
            )

    def test_escuchar_stops_on_409_when_not_owner_of_pid(self):
        err = urllib.error.HTTPError("https://api.telegram.org", 409, "Conflict", {}, io.BytesIO(b"{}"))
        (self.root / "telegram.pid").write_text("999999", encoding="utf-8")
        with patch.object(gateway, "actualizaciones", side_effect=err), patch("builtins.print") as mock_print:
            gateway.escuchar(self.root, "tok", AUTORIZADOS, vueltas=5)
            self.assertTrue(any("conflicto 409" in str(c) for c in mock_print.call_args_list))

    def test_escuchar_stops_after_three_consecutive_409_conflicts_for_owner(self):
        err = urllib.error.HTTPError("https://api.telegram.org", 409, "Conflict", {}, io.BytesIO(b"{}"))
        (self.root / "telegram.pid").write_text(str(os.getpid()), encoding="utf-8")
        calls = []

        def mock_actualizaciones(*args, **kwargs):
            calls.append(1)
            raise err

        with (
            patch.object(gateway, "actualizaciones", side_effect=mock_actualizaciones),
            patch("builtins.print") as mock_print,
        ):
            gateway.escuchar(self.root, "tok", AUTORIZADOS, vueltas=10)
            self.assertEqual(len(calls), 3)
            self.assertTrue(any("deteniendo escucha por conflicto 409" in str(c) for c in mock_print.call_args_list))

    def test_buscar_ejecutable_resolves_fallback_user_path_on_windows(self):
        with tempfile.TemporaryDirectory() as fake_home:
            user_bin = Path(fake_home) / ".local/bin"
            user_bin.mkdir(parents=True)
            fake_claude = user_bin / ("claude.cmd" if os.name == "nt" else "claude")
            fake_claude.write_text("echo fake claude", encoding="utf-8")
            if os.name != "nt":
                fake_claude.chmod(0o755)

            real_which = shutil.which

            def mock_which(cmd, mode=os.F_OK | os.X_OK, path=None):
                if path is None:
                    return None
                return real_which(cmd, mode, path)

            with (
                patch("shutil.which", side_effect=mock_which),
                patch("pathlib.Path.home", return_value=Path(fake_home)),
                patch.dict(os.environ, {"PATH": ""}, clear=True),
            ):
                if hasattr(motor, "buscar_ejecutable"):
                    res = motor.buscar_ejecutable("claude")
                else:
                    res = None
                self.assertIsNotNone(res)
                self.assertEqual(Path(res).stem.lower(), "claude")

    def test_buscar_ejecutable_expands_registry_variables_such_as_userprofile(self):
        with tempfile.TemporaryDirectory() as fake_custom:
            custom_bin = Path(fake_custom) / "custom_bin"
            custom_bin.mkdir()
            fake_exe = custom_bin / ("custom_arnes.cmd" if os.name == "nt" else "custom_arnes")
            fake_exe.write_text("echo fake", encoding="utf-8")
            if os.name != "nt":
                fake_exe.chmod(0o755)

            with patch.dict(os.environ, {"MY_CUSTOM_DIR": fake_custom, "PATH": ""}, clear=True):

                class FakeWinreg:
                    HKEY_CURRENT_USER = 1
                    REG_EXPAND_SZ = 2

                    @staticmethod
                    def OpenKey(*args):
                        class Key:
                            def __enter__(self):
                                return self

                            def __exit__(self, *a):
                                pass

                        return Key()

                    @staticmethod
                    def QueryValueEx(k, name):
                        return "%MY_CUSTOM_DIR%\\custom_bin", 2

                    @staticmethod
                    def ExpandEnvironmentStrings(s):
                        return os.path.expandvars(s)

                with (
                    patch.object(motor, "winreg", FakeWinreg),
                    patch("pathlib.Path.home", return_value=Path(fake_custom)),
                ):
                    res = motor.buscar_ejecutable("custom_arnes")
                    self.assertIsNotNone(res)
                    self.assertEqual(Path(res).resolve(), fake_exe.resolve())

    def test_escuchar_avisa_una_sola_vez_y_limpia_orquestar_pid_huerfano(self):
        (self.root / motor.PID).write_text("888888", encoding="utf-8")
        (self.root / motor.ESPERA).write_text('{"hasta": "2099-01-01T00:00:00+00:00"}', encoding="utf-8")
        with (
            patch.object(motor, "pid_vivo", return_value=None),
            patch.object(gateway, "actualizaciones", return_value=[]),
            patch.object(motor, "enviar", return_value=True) as enviar,
            patch("builtins.print"),
        ):
            gateway.escuchar(self.root, "tok", {"12345"}, vueltas=2)

        self.assertEqual(enviar.call_count, 1)
        self.assertEqual(enviar.call_args.args[0], "tok")
        self.assertEqual(enviar.call_args.args[1], "12345")
        self.assertIn("pid 888888", enviar.call_args.args[2])
        self.assertIn("terminó inesperadamente", enviar.call_args.args[2])
        self.assertFalse((self.root / motor.PID).exists())
        self.assertFalse((self.root / motor.ESPERA).exists())

        # Fallo transitorio de envío conserva orquestar.pid para reintentar en el siguiente ciclo
        (self.root / motor.PID).write_text("888889", encoding="utf-8")
        with (
            patch.object(motor, "pid_vivo", return_value=None),
            patch.object(gateway, "actualizaciones", return_value=[]),
            patch.object(motor, "enviar", side_effect=[False, True]) as enviar_reintento,
            patch("builtins.print"),
        ):
            gateway.escuchar(self.root, "tok", {"12345"}, vueltas=1)
        self.assertEqual(enviar_reintento.call_count, 2)
        self.assertFalse((self.root / motor.PID).exists())

        # Si un bucle nuevo sobrescribe orquestar.pid durante el envío, no se borra el PID nuevo
        (self.root / motor.PID).write_text("888890", encoding="utf-8")

        def simular_relanzamiento(*_args, **_kwargs):
            motor.escribir_pid(self.root, 999991)
            return True

        with (
            patch.object(motor, "pid_vivo", return_value=None),
            patch.object(motor, "enviar", side_effect=simular_relanzamiento),
            patch("builtins.print"),
        ):
            self.assertFalse(gateway.vigilar_caida_bucle(self.root, "tok", {"12345"}))
        self.assertEqual((self.root / motor.PID).read_text(encoding="utf-8").strip(), "999991")

        # Si el PID está vivo, no borra orquestar.pid ni envía aviso
        (self.root / motor.PID).write_text("777777", encoding="utf-8")
        with (
            patch.object(motor, "pid_vivo", return_value=777777),
            patch.object(gateway, "actualizaciones", return_value=[]),
            patch.object(motor, "enviar") as enviar_vivo,
        ):
            gateway.escuchar(self.root, "tok", {"12345"}, vueltas=1)
        enviar_vivo.assert_not_called()
        self.assertTrue((self.root / motor.PID).exists())

    def test_gateway_estricto_reintenta_sin_perder_lectura_ni_sesion_y_para_ante_bloqueo(self):
        cfg = {
            "telegram": {
                "harness": "codex",
                "model": "astra",
                "effort": "max",
                "estricto": True,
                "reserva": [{"harness": "agy"}],
            }
        }
        with (
            patch.object(motor, "config", return_value=cfg),
            patch.object(motor, "buscar_ejecutable", return_value="codex"),
            patch.object(motor, "avisar") as aviso,
            patch.object(
                motor,
                "lanzar",
                side_effect=[
                    (124, {"sesion": "hilo-1", "sin_progreso": True}, ""),
                    (0, {"sesion": "hilo-1"}, "Respuesta"),
                    (1, {}, "401 token caducado"),
                ],
            ) as lanzar,
        ):
            self.assertIn("Respuesta", self.responder("Consulta"))
            self.assertEqual(lanzar.call_count, 2)
            for intento in lanzar.call_args_list:
                self.assertIsNone(intento.kwargs["timeout"])
                self.assertEqual(intento.kwargs["inactividad"], 900)
                self.assertIn('model_reasoning_effort="max"', intento.args[0])
                self.assertIn("astra", intento.args[0])
            cmd = lanzar.call_args.args[0]
            self.assertIn("hilo-1", cmd)
            self.assertIn('sandbox_mode="read-only"', cmd)
            self.assertIn("401 token caducado", self.responder("Segunda consulta"))
            self.assertEqual(lanzar.call_count, 3)
            aviso.assert_called_once()
        decisiones = [m["decision"] for m in motor.leer_metricas(self.root) if "decision" in m]
        self.assertEqual(decisiones, ["reintentar", "parar"])

    def test_gateway_conmuta_a_reserva_ante_timeout_124_y_extrae_stream_json_agy(self):
        import json

        salida_stream = (
            '{"event":"result","result":{"conversation_id":"c1","status":"SUCCESS","response":"Respuesta stream"}}'
        )
        self.assertEqual(gateway.extraer_respuesta(salida_stream, "agy"), "Respuesta stream")

        (self.root / "orchestration.json").write_text(
            json.dumps(
                {
                    "telegram": {
                        "harness": "codex",
                        "model": "gpt-lento",
                        "reserva": [{"harness": "agy", "model": "gemini-rapido"}],
                    }
                }
            ),
            encoding="utf-8",
        )
        llamados = []

        def fake_lanzar(cmd, root, harness, **kw):
            llamados.append(harness)
            if harness == "codex":
                return 124, {"timeout": True, "inactividad": True, "modelos": {}, "duracion_s": 120}, ""
            return 0, {"sesion": "s-agy", "modelos": {}, "duracion_s": 2}, '{"response": "Desde reserva"}'

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_lanzar),
        ):
            resp = self.responder("¿Cómo va el proyecto?")

        self.assertEqual(llamados, ["codex", "agy"])
        self.assertIn("Desde reserva", resp)

    def test_gateway_respeta_intervencion_estructurada_sin_probar_reserva(self):
        (self.root / "orchestration.json").write_text(
            '{"telegram":{"harness":"agy","reserva":[{"harness":"codex"}]}}', encoding="utf-8"
        )
        salida = '{"event":"step_update","step_update":{"response":"para: humano"}}'
        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", return_value=(1, {"intervencion": "para: humano"}, salida)) as lanzar,
            patch.object(motor, "avisar"),
        ):
            with self.assertRaisesRegex(gateway.GatewayNoDisponible, "intervención humana"):
                gateway.conversar(self.root, 12345, "Consulta")
        lanzar.assert_called_once()


if __name__ == "__main__":
    unittest.main()
