"""Pruebas rápidas y completas del núcleo ligero de orquestación (v1.3)."""

from contextlib import nullcontext
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from tests import aislamiento_telegram  # noqa: F401

SPEC = importlib.util.spec_from_file_location(
    "orquestar", Path(__file__).resolve().parents[1] / "skills" / "orquestar" / "orquestar.py"
)
motor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(motor)


class OrquestadorLigeroTests(unittest.TestCase):
    """Verifica selección de estado, revisión directa sin secretarios, modelos/cuotas, métricas y preguntas."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.escribir("task_config.yaml", 'project:\n  name: Demo\n  prefix: "DEM"\n  version: "v0.1.0"\n')
        for doc in ("requirements.md", "req_analysis.md", "platform_plan.md", "work_plan.md"):
            self.escribir(f"docs/requirements/{doc}", "# ok\n")
        self.escribir("docs/requirements/platform_review.md", "**Veredicto:** APROBADO\n")

    def escribir(self, rel: str, texto: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
        return p

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, encoding="utf-8").strip()

    def iniciar_git(self, rama):
        self.git("init", "-qb", rama)
        self.git("config", "user.name", "Pruebas")
        self.git("config", "user.email", "pruebas@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def tarea(
        self,
        iid: str,
        status: str = "planned",
        version: str = "v0.1.0",
        dif: str = "media",
        deps=(),
        weight: int = 100,
        extra: str = "",
    ):
        carpeta = "bugs" if iid.startswith("B-") else "tasks"
        deps_txt = json.dumps(list(deps))
        return self.escribir(
            f"docs/plan/{carpeta}/{iid}.md",
            f'---\nid: {iid}\ntitle: "{iid}"\nversion: "{version}"\nstatus: {status}\n'
            f"dificultad: {dif}\nweight: {weight}\ndepende_de: {deps_txt}\n{extra}---\n\n# {iid}\n",
        )

    def test_selector_prioriza_bugs_respeta_dependencias_y_cierra_version(self):
        self.tarea("T-DEM-0001", "planned", weight=10)
        self.tarea("T-DEM-0002", "planned", deps=("T-DEM-0001",), weight=5)
        self.tarea("B-DEM-0001", "planned", weight=50)
        self.tarea("T-DEM-0010", "planned", version="v0.2.0", weight=10)

        with patch.object(motor, "git", return_value="main"), patch.object(motor, "motivo_apertura", return_value=""):
            self.assertEqual(motor.estado(self.root), ("PASO", "start-version", "v0.1"))

        with patch.object(motor, "git", return_value="release/v0.1"):
            # Bug va antes que tarea aunque tenga mayor weight cuando ambos están planned
            self.assertEqual(motor.estado(self.root), ("PASO", "bug-fix", "B-DEM-0001", "release/v0.1"))

            # Una tarea in_progress tiene prioridad sobre un bug planned
            self.tarea("T-DEM-0001", "in_progress", weight=10)
            self.assertEqual(motor.estado(self.root), ("PASO", "task-dev", "T-DEM-0001", "release/v0.1"))
            self.tarea("T-DEM-0001", "planned", weight=10)
            self.assertEqual(motor.estado(self.root), ("PASO", "bug-fix", "B-DEM-0001", "release/v0.1"))

            # Completar bug y aprobar revisión -> pasa a T-DEM-0001 (T-DEM-0002 depende de T-DEM-0001)
            self.tarea("B-DEM-0001", "completed")
            self.escribir("docs/review/code_reviews/B-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
            self.assertEqual(motor.estado(self.root), ("PASO", "task-dev", "T-DEM-0001", "release/v0.1"))

            self.tarea("T-DEM-0001", "completed")
            self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
            self.assertEqual(motor.estado(self.root), ("PASO", "task-dev", "T-DEM-0002", "release/v0.1"))

            self.tarea("T-DEM-0002", "completed")
            self.escribir("docs/review/code_reviews/T-DEM-0002-code-review.md", "**Veredicto:** APROBADO\n")
            self.assertEqual(motor.estado(self.root), ("PASO", "revisar-version", "v0.1", "release/v0.1"))

            self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\n")
            est = motor.estado(self.root)
            self.assertEqual(est[0], "PARAR")
            self.assertTrue(est[1].startswith("Versión v0.1 terminada."))

    def test_estado_reutiliza_las_rutas_del_backlog_para_revisar(self):
        primera = self.tarea("B-DEM-0001", "completed")
        segunda = self.tarea("B-DEM-0002", "completed")
        ruta_historica = segunda.with_name("ficha-historica.md")
        segunda.rename(ruta_historica)
        pendiente = self.tarea("T-DEM-0001")
        self.escribir("docs/review/code_reviews/B-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "frontmatter", wraps=motor.frontmatter) as leer_ficha,
        ):
            self.assertEqual(motor.estado(self.root), ("PASO", "revisar-tarea", "B-DEM-0002", "release/v0.1"))

        self.assertCountEqual(
            [lectura.args[0] for lectura in leer_ficha.call_args_list], [primera, ruta_historica, pendiente]
        )

    def test_cache_verificacion_por_huella_producto_ignora_cambios_en_docs_plan_y_review(self):
        self.escribir("app.py", "X = 1\n")
        ejecuciones = []

        def fake_run(cmd, **kw):
            ejecuciones.append(cmd)
            return motor.subprocess.CompletedProcess(cmd, 0)

        with patch.object(motor.subprocess, "run", side_effect=fake_run):
            self.assertEqual(motor.verificar(self.root, "python -m unittest"), 0)
            self.assertEqual(len(ejecuciones), 1)

            # Editar backlog o informes de revisión NO invalida la huella de producto
            self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\n")
            self.tarea("T-DEM-0099", "backlog", version="")
            self.assertEqual(motor.verificar(self.root, "python -m unittest"), 0)
            self.assertEqual(len(ejecuciones), 1)

            # Editar código de producto SÍ reejecuta la verificación
            self.escribir("app.py", "X = 2\n")
            self.assertEqual(motor.verificar(self.root, "python -m unittest"), 0)
            self.assertEqual(len(ejecuciones), 2)

    def test_perfil_estricto_por_rol_no_conmuta_ni_reduce_esfuerzo(self):
        iid = "T-DEM-0348"
        reserva = [{"harness": "agy", "model": "gemini-reserva", "effort": "low"}]
        self.escribir(
            "orchestration.json",
            json.dumps({rol: {"harness": "agy", "reserva": reserva} for rol in ("artemisa", "hades")}),
        )
        self.tarea(
            iid,
            extra="perfil: {estricto: true, artemisa: {harness: codex, model: gpt-6.3-astra, effort: max}, "
            "hades: {harness: agy, model: gemini-4-neon, effort: high}}\n",
        )
        for rol, paso, arnes, modelo, esfuerzo in (
            ("artemisa", "task-dev", "codex", "gpt-6.3-astra", "max"),
            ("hades", "revisar-tarea", "agy", "gemini-4-neon", "high"),
        ):
            for resultado in (0, 1):
                with (
                    self.subTest(rol=rol, resultado=resultado),
                    patch.object(motor, "buscar_ejecutable", side_effect=lambda exe: exe),
                    patch.object(
                        motor, "lanzar", side_effect=lambda *_a, **_kw: (resultado, {"modelos": {}}, "HTTP 503")
                    ) as lanzar,
                ):
                    codigo, registro, _ = motor._invocar_con_reservas(self.root, rol, paso, iid, "haz la ficha")
                    self.assertEqual(codigo, resultado)
                    self.assertEqual(lanzar.call_count, 1)
                    cmd, _, usado = lanzar.call_args.args
                    self.assertEqual(usado, arnes)
                    self.assertIn(modelo, cmd)
                    self.assertIn(f'model_reasoning_effort="{esfuerzo}"' if arnes == "codex" else esfuerzo, cmd)
                    self.assertEqual(registro["modelo"], modelo)
                    self.assertEqual(registro["esfuerzo"], esfuerzo)
                    self.assertEqual(registro["perfil_solicitado"]["modelo"], modelo)

        with (
            patch.object(motor, "configuraciones_con_cuota", return_value=[]),
            patch.object(motor, "lanzar") as lanzar,
        ):
            codigo, registro, aviso = motor._invocar_con_reservas(
                self.root, "artemisa", "task-dev", iid, "haz la ficha"
            )
            self.assertEqual(codigo, 75)
            self.assertTrue(registro["sin_cuota"])
            self.assertIn("gpt-6.3-astra", aviso)
            lanzar.assert_not_called()

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda exe: None if exe == "codex" else exe),
            patch.object(motor, "registrar_ausencia"),
            patch.object(motor, "lanzar") as lanzar,
        ):
            codigo, _, aviso = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", iid, "haz la ficha")
            self.assertEqual(codigo, 127)
            self.assertIn("codex", aviso)
            lanzar.assert_not_called()

        salida = io.StringIO()
        with patch("sys.stdout", salida):
            self.assertEqual(motor.main(["--root", str(self.root), "--perfil-ficha", iid]), 0)
        consulta = json.loads(salida.getvalue())
        self.assertEqual(consulta["artemisa"]["modelo"], "gpt-6.3-astra")
        self.assertEqual(consulta["hades"]["esfuerzo"], "high")
        self.assertFalse(consulta["hades"]["permite_reservas"])

    def test_agente_solo_atribuye_dictamenes_de_la_invocacion_correcta(self):
        self.enterContext(patch.object(motor.inventario, "comprobar_trabajo", return_value="release/v0.1"))
        iid = "T-DEM-0044"
        self.tarea(
            iid, "completed", extra="perfil: {estricto: true, hades: {harness: agy, model: neon, effort: high}}\n"
        )
        informe = self.escribir(f"docs/review/code_reviews/{iid}-code-review.md", "**Veredicto:** APROBADO\n")
        with (
            patch.dict(motor.os.environ, ORQUESTAR_ID=iid, ORQUESTAR_PASO="task-dev"),
            patch.object(motor, "buscar_ejecutable", return_value=None) as buscar,
            patch.object(motor, "lanzar") as lanzar,
        ):
            self.assertEqual(motor.agente(self.root, "hades", "revisa"), 127)
            lanzar.assert_not_called()
            self.assertNotIn("veredicto", motor.leer_metricas(self.root)[-1])
            buscar.return_value = "agy"
            lanzar.return_value = (1, {}, "**Veredicto:** APROBADO")
            self.assertEqual(motor.agente(self.root, "hades", "revisa"), 1)
            self.assertNotIn("veredicto", motor.leer_metricas(self.root)[-1])
            lanzar.return_value = (0, {}, "")
            self.assertEqual(motor.agente(self.root, "hades", "revisa"), 0)
            self.assertNotIn("veredicto", motor.leer_metricas(self.root)[-1])

            def revisar(*args, **kwargs):
                informe.write_text("**Veredicto:** RECHAZADO\n", encoding="utf-8")
                return 0, {}, ""

            lanzar.side_effect = revisar
            self.assertEqual(motor.agente(self.root, "hades", "revisa"), 0)
            self.assertEqual(motor.leer_metricas(self.root)[-1]["veredicto"], "RECHAZADO")
            rechazo = informe.read_text(encoding="utf-8")
            self.assertIn("**Veredicto:** RECHAZADO", rechazo)
            self.assertIn(f"Ficha: {iid}", rechazo)
            self.assertIn("Fecha: ", rechazo)
            self.assertIn(f"Producto revisado: {motor.huella_producto(self.root)}", rechazo)

            def intento_fallido(*args, **kwargs):
                informe.write_text("**Veredicto:** APROBADO\n", encoding="utf-8")
                return 1, {}, "HTTP 503"

            lanzar.side_effect = intento_fallido
            self.assertEqual(motor.agente(self.root, "hades", "revisa"), 1)
            self.assertEqual(informe.read_text(encoding="utf-8"), rechazo)
            informe.unlink()
            self.assertEqual(motor.agente(self.root, "hades", "revisa"), 1)
            self.assertFalse(informe.exists())

    def test_revision_directa_no_sella_un_fallo_ni_un_informe_anterior(self):
        iid = "T-DEM-0044"
        self.tarea(iid, "completed", extra="perfil: {estricto: true, harness: agy, model: fijo}\n")
        anterior = "**Veredicto:** RECHAZADO\n"
        informe = self.escribir(f"docs/review/code_reviews/{iid}-code-review.md", anterior)

        def fallo_parcial(*args, **kwargs):
            informe.write_text("**Veredicto:** APROBADO\n", encoding="utf-8")
            return 1, {}, ""

        with patch.object(motor, "buscar_ejecutable", return_value="agy"), patch.object(motor, "lanzar") as lanzar:
            for resultado in ((1, {}, "**Veredicto:** APROBADO"), (0, {}, ""), fallo_parcial):
                lanzar.side_effect = resultado if callable(resultado) else [resultado, resultado]
                estado, _ = motor._ejecutar_revision_directa(self.root, "revisar-tarea", iid, "release/v0.1")
                self.assertEqual(estado, "SIN_PROGRESO")
                self.assertNotIn("veredicto", motor.leer_metricas(self.root)[-1])
                self.assertEqual(informe.read_text(encoding="utf-8"), anterior)

    def test_esfuerzo_no_admitido_y_cuota_previa_no_simulan_una_ejecucion(self):
        self.enterContext(patch.object(motor.inventario, "comprobar_trabajo", return_value="release/v0.1"))
        iid = "T-DEM-0044"
        with (
            patch.dict(motor.os.environ, ORQUESTAR_ID=iid),
            patch.object(motor, "buscar_ejecutable", side_effect=lambda exe: exe),
            patch.object(motor, "lanzar", return_value=(0, {}, "")) as lanzar,
        ):
            for arnes in ("gemini", "cursor"):
                self.tarea(iid, extra=f"perfil: {{estricto: true, harness: {arnes}, model: fijo, effort: high}}\n")
                self.assertNotEqual(motor.agente(self.root, "hades", "revisa"), 0)
                evento = motor.leer_metricas(self.root)[-1]
                self.assertIn("esfuerzo", evento["motivo"])
                self.assertFalse(evento["perfil_solicitado"]["admite_esfuerzo"])
                self.assertNotIn("esfuerzo", evento)
            self.tarea(iid, extra="perfil: {estricto: true, harness: agy, model: fijo, effort: high}\n")
            with patch.object(motor, "configuraciones_con_cuota", return_value=[]):
                self.assertEqual(motor.agente(self.root, "hades", "revisa"), 75)
            eventos = [r for r in motor.leer_metricas(self.root) if r.get("id") == iid and r["codigo"] == 75]
            self.assertEqual(len(eventos), 1)
            self.assertIn("cuota", eventos[0]["motivo"])
            self.assertEqual(eventos[0]["perfil_solicitado"]["modelo"], "fijo")
            self.assertNotIn("modelo", eventos[0])
            self.assertEqual(motor.perfiles.consumo_cuotas(self.root)[1], {})
            lanzar.assert_not_called()

    def test_modelos_dificultad_perfil_cuota_y_conmutacion_a_reserva(self):
        cfg = {
            "artemisa": {
                "harness": "codex",
                "model": "gpt-6.1-sol",
                "dificultad": {
                    "sencilla": {"harness": "agy", "model": "gemini-3.8-flash", "effort": "low"},
                    "dificil": {
                        "harness": "claude",
                        "model": "claude-opus-5-5",
                        "effort": "high",
                        "reserva": [{"harness": "agy", "model": "gemini-4-carbon", "effort": "medium"}],
                    },
                },
            }
        }
        self.escribir("orchestration.json", json.dumps(cfg))
        self.tarea("T-DEM-0001", "planned", dif="sencilla")
        self.tarea("T-DEM-0002", "planned", dif="dificil")
        self.tarea("T-DEM-0003", "planned", dif="media", extra='perfil: {"harness": "agy", "model": "custom-m"}\n')

        self.assertEqual(
            motor.perfiles.rol_de(self.root, "task-dev", "sencilla", "T-DEM-0001", motor.fichero_de)[1]["model"],
            "gemini-3.8-flash",
        )
        self.assertEqual(
            motor.perfiles.rol_de(self.root, "task-dev", "media", "T-DEM-0003", motor.fichero_de)[1]["model"],
            "custom-m",
        )

        # Redondeo math.ceil en espera de cuota (ej. 299.2s -> 300s)
        self.assertEqual(motor.espera_cuota("429 rate limit exceeded, resets in 299.2s"), 300)

        # Conmutación inmediata de claude (sin cuota) a reserva agy/gemini-4-carbon
        invocados = []

        def fake_lanzar(cmd, root, harness, **kw):
            invocados.append((harness, cmd))
            if harness == "claude":
                return 1, {"modelos": {}, "duracion_s": 1}, "Error: rate limit exceeded, try again in 120s"
            return (
                0,
                {
                    "modelos": {
                        "gemini-4-carbon": {"entrada": 100, "salida": 40, "cache_leida": 200, "razonamiento": 10}
                    },
                    "duracion_s": 5,
                },
                "Hecho",
            )

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_lanzar),
        ):
            cod, m, sal = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", "T-DEM-0002", "haz T2")

        self.assertEqual(cod, 0)
        self.assertEqual([h for h, _ in invocados], ["claude", "agy"])
        self.assertEqual(m["modelo"], "gemini-4-carbon")
        # Claude queda registrado como bloqueado por cuota en consumo_cuotas
        _, bloqueos = motor.consumo_cuotas(self.root)
        self.assertIn(("claude", "claude-opus-5-5"), bloqueos)

    def test_bucle_ejecuta_hades_directo_sin_secretario_y_no_repite_suite_al_commitear_arquitectura(self):
        self.escribir("app.py", "OK = True\n")
        self.tarea("T-DEM-0001", "completed")
        llamadas_rol = []
        ejecuciones_suite = []

        def fake_invocar(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            llamadas_rol.append((rol, paso, iid))
            if paso == "revisar-tarea":
                self.escribir(
                    "docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\nTodo bien.\n"
                )
            elif paso == "revisar-version":
                self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\nSin hallazgos.\n")
            return (
                0,
                {
                    "modelos": {
                        "gemini-4-carbon": {"entrada": 500, "salida": 80, "cache_leida": 1000, "razonamiento": 20}
                    },
                    "duracion_s": 4,
                },
                "APROBADO",
            )

        def fake_run(cmd, **kw):
            if cmd == "suite-falsa":
                ejecuciones_suite.append(cmd)
            return motor.subprocess.CompletedProcess(cmd, 0, "", "")

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar),
            patch.object(motor.subprocess, "run", side_effect=fake_run),
            patch.object(motor, "avisar"),
        ):
            rc = motor.bucle(self.root, test_cmd="suite-falsa", espera_max=0)

        self.assertEqual(rc, 0)
        # Hades invocado directamente sin ningún paso intermedio de Artemisa/Atenea
        self.assertEqual(llamadas_rol, [("hades", "revisar-tarea", "T-DEM-0001"), ("hades", "revisar-version", "v0.1")])
        # Suite ejecutada UNA SOLA VEZ aunque revisar-version escribió v0.1-arquitectura.md
        self.assertEqual(len(ejecuciones_suite), 1)
        # Huella sellada automáticamente
        self.assertIn(
            "Producto revisado:",
            (self.root / "docs/review/code_reviews/T-DEM-0001-code-review.md").read_text(encoding="utf-8"),
        )

        # Métricas consultables sin errores
        buf = io.StringIO()
        self.assertEqual(motor.metricas.mostrar(self.root, motor.backlog(self.root), "ultima", None, buf), 0)
        self.assertIn("T-DEM-0001", buf.getvalue())

    def test_suite_roja_registra_bug_lo_corrige_y_reanuda_revision(self):
        version = "v0.1.4"
        self.escribir("task_config.yaml", f"project:\n  prefix: DEM\n  version: {version}\n")
        self.tarea("B-DEM-0007", "completed", version=version)
        self.escribir("docs/review/code_reviews/B-DEM-0007-code-review.md", "**Veredicto:** APROBADO\n")
        self.escribir("orchestration.json", '{"execution": {"critical_paths": ["suite.py"]}}\n')
        suite = self.escribir("suite.py", "import sys\nprint('fallo de cierre', file=sys.stderr)\nsys.exit(7)\n")
        huella_anterior = motor.huella_producto(self.root)
        revision_version = self.escribir(
            f"docs/review/versions/{version}-arquitectura.md",
            f"**Veredicto:** APROBADO\nProducto revisado: {huella_anterior}\n",
        )
        self.iniciar_git(f"hotfix/{version}")
        comando = f'"{sys.executable}" suite.py'
        pasos = []

        def fake_invocar(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            pasos.append((rol, paso, iid))
            if paso == "bug-fix":
                ficha = motor.fichero_de(root, iid)
                self.assertEqual(motor.frontmatter(ficha)["version"], version)
                evidencia = ficha.read_text(encoding="utf-8")
                self.assertIn(comando, evidencia)
                self.assertIn("Código: 7", evidencia)
                self.assertIn("fallo de cierre", evidencia)
                suite.write_text("print('suite verde')\n", encoding="utf-8")
                motor.intervencion._actualizar_estado_ficha(ficha, "completed")
            return 0, {}, "**Veredicto:** APROBADO\n"

        with (
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar),
            patch.object(motor, "avisar") as avisar,
        ):
            self.assertEqual(motor.bucle(self.root, test_cmd=comando, espera_max=0), 0)

        self.assertEqual(
            pasos,
            [
                ("artemisa", "bug-fix", "B-DEM-0008"),
                ("hades", "revisar-tarea", "B-DEM-0008"),
                ("hades", "revisar-version", version),
            ],
        )
        registros = (self.root / motor.EVIDENCIAS).read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(fila)["codigo"] for fila in registros], [7, 0])
        self.assertIn(
            f"Producto revisado: {motor.huella_producto(self.root)}", revision_version.read_text(encoding="utf-8")
        )
        self.assertEqual([llamada.args[1] for llamada in avisar.call_args_list], ["version"])
        self.escribir("otra-tarea.txt", "Cambio posterior\n")
        self.assertIn("terminada", motor.estado(self.root)[1])

    def test_suite_roja_reabre_mismo_bug_escala_y_limita_intentos_entre_lanzamientos(self):
        self.tarea("T-DEM-0001", "completed")
        self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
        self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\n")
        self.escribir("suite.py", "print('fallo persistente')\nraise SystemExit(4)\n")
        self.escribir("orchestration.json", '{"execution": {"critical_paths": ["app.py"]}}\n')
        # La integración anterior cubre alta, revisión y commit con Git real.
        # Aquí interesan la reapertura, los seis intentos y la persistencia.
        rama = "release/v0.1"
        altas = motor.altas_backlog._Altas(self.root, rama)

        def guardar(archivos, mensaje, **kwargs):
            for ruta, contenido in archivos.items():
                ruta.parent.mkdir(parents=True, exist_ok=True)
                ruta.write_bytes(contenido)
            return "commit-simulado"

        asignar_id = self.enterContext(patch.object(altas, "_siguiente", return_value="B-DEM-0001"))
        self.enterContext(patch.object(altas, "_guardar", side_effect=guardar))
        self.enterContext(patch.object(motor.altas_backlog, "operacion", return_value=nullcontext(altas)))
        self.enterContext(patch.object(motor, "git", return_value=rama))
        self.enterContext(
            patch.object(
                motor,
                "_verificar",
                side_effect=lambda root, *a, **kw: (4, motor.huella_producto(root), "fallo persistente"),
            )
        )
        comando = f'"{sys.executable}" suite.py'
        dificultades = []
        revisiones = []

        def fake_invocar(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            if paso == "bug-fix":
                self.assertEqual(iid, "B-DEM-0001")
                ficha = motor.fichero_de(root, iid)
                dificultades.append(motor.frontmatter(ficha)["dificultad"])
                ronda = len(dificultades)
                self.escribir("app.py", f"VERSION = {ronda}\n")
                motor.intervencion._actualizar_estado_ficha(ficha, "completed", nota=f"Nota de reparación {ronda}.")
            elif paso == "revisar-tarea":
                revisiones.append(len(dificultades))
            return 0, {}, "**Veredicto:** APROBADO\n"

        with (
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar),
            patch.object(motor, "avisar") as avisar,
        ):
            self.assertEqual(motor.bucle(self.root, test_cmd=comando, max_pasos=2, espera_max=0), 0)
            ficha = motor.fichero_de(self.root, "B-DEM-0001")
            self.assertEqual(motor.frontmatter(ficha)["suite_intentos"], 1)
            self.assertEqual(motor.bucle(self.root, test_cmd=comando, espera_max=0), 1)

        asignar_id.assert_called_once()
        self.assertEqual(dificultades, ["media"] * 3 + ["dificil"] * 3)
        self.assertEqual(revisiones, list(range(1, 7)))
        _, bugs_dir = motor.backlog_dirs(self.root)
        (ficha,) = bugs_dir.glob("*.md")
        self.assertEqual(motor.frontmatter(ficha)["status"], "blocked")
        self.assertIn("fallo persistente", ficha.read_text(encoding="utf-8"))
        for ronda in range(1, 7):
            self.assertIn(f"Nota de reparación {ronda}.", ficha.read_text(encoding="utf-8"))
        self.assertEqual(avisar.call_args.args[1], "bloqueo")
        self.assertIn("B-DEM-0001", avisar.call_args.args[2])

    def test_revision_renovada_exige_dictamen_de_la_invocacion_actual(self):
        version = "v0.1"
        huella_anterior = "a" * 64
        self.tarea("B-DEM-0001", "completed", extra=f"suite_huella_fallo: {huella_anterior}\n")
        informe = self.escribir(
            f"docs/review/versions/{version}-arquitectura.md",
            f"**Veredicto:** APROBADO\nProducto revisado: {huella_anterior}\n",
        )

        def revision_interrumpida(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            with informe.open("a", encoding="utf-8") as anterior:
                anterior.write("\nUna nota parcial.\n")
            return 1, {}, "La revisión se interrumpió."

        def revision_sin_dictamen(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            return 0, {}, "El informe anterior contiene **Veredicto:** APROBADO."

        def revision_nueva(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            ruta = prompt.split("Escribe el informe en `", 1)[1].split("`", 1)[0]
            self.assertNotEqual(root / ruta, informe)
            self.assertIn(root / ruta, kw["informes"])
            huella_previa = motor.supervision.huella(root, iid, kw["informes"])
            (root / ruta).write_text("**Veredicto:** APROBADO\n\nDictamen nuevo.\n", encoding="utf-8")
            self.assertNotEqual(motor.supervision.huella(root, iid, kw["informes"]), huella_previa)
            return 0, {}, "Informe guardado."

        with patch.object(motor, "_invocar_con_reservas", side_effect=revision_interrumpida) as invocar:
            resultado, _ = motor._ejecutar_revision_directa(self.root, "revisar-version", version, "release/v0.1")
            self.assertEqual(resultado, "SIN_PROGRESO")
            self.assertIn(huella_anterior, informe.read_text(encoding="utf-8"))
            invocar.side_effect = revision_sin_dictamen
            resultado, _ = motor._ejecutar_revision_directa(self.root, "revisar-version", version, "release/v0.1")
            self.assertEqual(resultado, "SIN_PROGRESO")
            self.assertIn(huella_anterior, informe.read_text(encoding="utf-8"))
            invocar.side_effect = revision_nueva
            resultado, _ = motor._ejecutar_revision_directa(self.root, "revisar-version", version, "release/v0.1")

        self.assertEqual(resultado, "OK")
        self.assertIn(f"Producto revisado: {motor.huella_producto(self.root)}", informe.read_text(encoding="utf-8"))

    def _ejemplo_replanteamiento(self, decisiones, codigo_verificacion=0):
        iid = "T-DEM-0001"
        self.tarea(iid, "completed")
        rechazo = "**Veredicto:** RECHAZADO\n- 🟠 (para: desarrollador): Falta X.\n"
        llamadas = []
        decisiones = iter(decisiones)

        def fake_invocar(root, rol, paso, arg, prompt, *args, **kw):
            llamadas.append((rol, paso))
            if paso == "revisar-tarea":
                self.escribir(f"docs/review/code_reviews/{iid}-code-review.md", rechazo)
                huella = motor.huella_producto(root)
                motor.registrar_evidencia(root, huella, "pruebas enfocadas", codigo_verificacion)
                motor.registrar(
                    root,
                    {
                        "tipo": "verificacion",
                        "id": iid,
                        "arbol": huella,
                        "comando": "pruebas enfocadas",
                        "codigo": codigo_verificacion,
                    },
                )
                return 0, {}, rechazo
            if paso == "replantear-tarea":
                self.assertEqual(rol, "evaluador")
                return (
                    0,
                    {"arnes": "codex", "modelo": "gpt-6.3-astra"},
                    "DECISION: " + next(decisiones) + "\nRazón concreta.",
                )
            if paso == "revisar-version":
                self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\n")
                return 0, {}, "**Veredicto:** APROBADO"
            self.tarea(iid, "completed")
            return 0, {}, "Corregido"

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar),
            patch.object(motor, "avisar") as aviso,
        ):
            rc = motor.bucle(self.root, espera_max=0)
        self.assertEqual(
            motor.motivo_informe(self.root / f"docs/review/code_reviews/{iid}-code-review.md"), "informe rechazado"
        )
        estado = motor.frontmatter(motor.fichero_de(self.root, iid))
        return rc, estado, llamadas, aviso

    def test_replanteamiento_acepta_tras_tres_rechazos_con_pruebas_verdes(self):
        rc, estado, llamadas, aviso = self._ejemplo_replanteamiento(["APROBAR"])
        self.assertEqual(rc, 0)
        self.assertEqual(estado["status"], "completed")
        self.assertEqual(llamadas.count(("hades", "revisar-tarea")), 3)
        self.assertEqual(llamadas.count(("evaluador", "replantear-tarea")), 1)
        self.assertTrue(any("evaluación independiente APROBAR" in str(c) for c in aviso.call_args_list))
        self.assertEqual(motor.motivo_revision(self.root, "T-DEM-0001"), "")

    def test_replanteamiento_bloquea_y_avisa_si_requiere_humano(self):
        rc, estado, llamadas, aviso = self._ejemplo_replanteamiento(["BLOQUEAR"])
        self.assertEqual(rc, 1)
        self.assertEqual(estado["status"], "blocked")
        self.assertEqual(estado["pendiente_de"], "humano")
        self.assertEqual(llamadas.count(("hades", "revisar-tarea")), 3)
        self.assertTrue(any("evaluación independiente BLOQUEAR" in str(c) for c in aviso.call_args_list))

    def test_replanteamiento_concede_una_correccion_y_no_bucles_infinitos(self):
        rc, estado, llamadas, aviso = self._ejemplo_replanteamiento(["CONTINUAR", "CONTINUAR"])
        self.assertEqual(rc, 1)
        self.assertEqual(estado["status"], "blocked")
        self.assertEqual(llamadas.count(("hades", "revisar-tarea")), 4)
        self.assertEqual(llamadas.count(("evaluador", "replantear-tarea")), 2)

    def test_replanteamiento_no_aprueba_pruebas_rojas(self):
        rc, estado, llamadas, aviso = self._ejemplo_replanteamiento(["APROBAR", "APROBAR"], codigo_verificacion=1)
        self.assertEqual(rc, 1)
        self.assertEqual(estado["status"], "blocked")
        self.assertEqual(llamadas.count(("hades", "revisar-tarea")), 4)
        self.assertEqual(motor.motivo_revision(self.root, "T-DEM-0001"), "informe rechazado")

    def test_evidencia_ausente_o_solo_de_otra_ficha_no_autoriza_el_arbitraje(self):
        huella = motor.huella_producto(self.root)
        self.assertFalse(motor._evidencia_actual_verde(self.root, huella, "T-DEM-0001"))
        motor.registrar_evidencia(self.root, huella, "pruebas ajenas", 0)
        motor.registrar(
            self.root,
            {"tipo": "verificacion", "id": "T-DEM-0002", "arbol": huella, "comando": "pruebas ajenas", "codigo": 0},
        )
        self.assertFalse(motor._evidencia_actual_verde(self.root, huella, "T-DEM-0001"))

    def test_hilos_separados_y_reanudados_de_verdad_en_cada_ronda_y_reinicio(self):
        self.tarea("T-DEM-0001")
        self.tarea("T-DEM-0002", weight=200)
        self.escribir(
            "orchestration.json",
            json.dumps(
                {
                    "artemisa": {"harness": "agy", "model": "neon", "effort": "high"},
                    "hades": {"harness": "codex", "model": "astra", "effort": "high"},
                }
            ),
        )
        llamadas = []

        def fake_lanzar(cmd, root, harness, *, contexto, entrada=None, **kw):
            rol, paso, iid = (contexto[k] for k in ("rol", "paso", "id"))
            hilo = f"{rol}-{iid}"
            reanudado = "resume" in cmd or "--conversation" in cmd
            anteriores = sum(c[0:2] == (rol, iid) for c in llamadas)
            llamadas.append((rol, iid, reanudado))
            if reanudado:
                self.assertIn(hilo, cmd)
                self.assertIn("Retoma", entrada or cmd[cmd.index("-p") + 1])
            if paso == "task-dev":
                self.tarea(iid, "completed", weight=100 if iid.endswith("1") else 200)
                return 0, {"sesion": hilo}, "Completado"
            if paso == "revisar-tarea":
                resultado = "RECHAZADO" if not anteriores and iid.endswith("1") else "APROBADO"
                informe = f"**Veredicto:** {resultado}\n"
                self.escribir(f"docs/review/code_reviews/{iid}-code-review.md", informe)
                return 0, {"sesion": hilo}, informe
            informe = "**Veredicto:** APROBADO\n"
            self.escribir("docs/review/versions/v0.1-arquitectura.md", informe)
            return 0, {"sesion": hilo}, informe

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "buscar_ejecutable", side_effect=lambda nombre: nombre),
            patch.object(motor, "lanzar", side_effect=fake_lanzar),
            patch.object(motor, "avisar"),
        ):
            self.assertEqual(motor.bucle(self.root, max_pasos=2, espera_max=0), 0)
            informe = self.root / "docs/review/code_reviews/T-DEM-0001-code-review.md"
            rechazo = informe.read_bytes()
            self.assertEqual(motor.bucle(self.root, espera_max=0), 0)
        (archivo,) = (informe.parent / "historial").glob("T-DEM-0001-*.md")
        self.assertEqual(archivo.read_bytes(), rechazo)
        self.assertIn(b"RECHAZADO", rechazo)
        self.assertIn(b"APROBADO", informe.read_bytes())
        self.assertEqual(
            llamadas[:6],
            [
                ("artemisa", "T-DEM-0001", False),
                ("hades", "T-DEM-0001", False),
                ("artemisa", "T-DEM-0001", True),
                ("hades", "T-DEM-0001", True),
                ("artemisa", "T-DEM-0002", False),
                ("hades", "T-DEM-0002", False),
            ],
        )

    def test_hilo_perdido_reintenta_nuevo_contexto_sin_mezclar_roles(self):
        self.escribir(
            "orchestration.json", json.dumps({"artemisa": {"harness": "codex", "model": "astra", "effort": "high"}})
        )
        sesiones = {
            "artemisa": {"perfil": ["codex", "astra", "high"], "sesion": "hilo-antiguo"},
            "hades": {"perfil": ["codex", "astra", "high"], "sesion": "hilo-hades"},
        }
        with (
            patch.object(motor, "buscar_ejecutable", return_value="codex"),
            patch.object(
                motor, "lanzar", side_effect=[(1, {}, "session not found"), (0, {"sesion": "hilo-nuevo"}, "OK")]
            ) as lanzador,
        ):
            codigo, _, _ = motor._invocar_con_reservas(
                self.root,
                "artemisa",
                "task-dev",
                "T-DEM-0001",
                "completo",
                sesiones=sesiones,
                prompt_reanudacion="corto",
            )
        self.assertEqual(codigo, 0)
        self.assertIn("hilo-antiguo", lanzador.call_args_list[0].args[0])
        self.assertEqual(lanzador.call_args_list[0].kwargs["entrada"], "corto")
        self.assertNotIn("resume", lanzador.call_args_list[1].args[0])
        self.assertEqual(lanzador.call_args_list[1].kwargs["entrada"], "completo")
        self.assertEqual(sesiones["artemisa"]["sesion"], "hilo-nuevo")
        self.assertEqual(sesiones["hades"]["sesion"], "hilo-hades")

    def test_conservar_hilo_de_reserva_si_sigue_disponible(self):
        self.escribir(
            "orchestration.json",
            json.dumps(
                {
                    "artemisa": {
                        "harness": "agy",
                        "model": "neon",
                        "effort": "high",
                        "reserva": [{"harness": "codex", "model": "astra", "effort": "high"}],
                    }
                }
            ),
        )
        sesiones = {
            "artemisa": {
                "perfil": ["codex", "astra", "high"],
                "solicitado": ["agy", "neon", "high"],
                "sesion": "hilo-reserva",
            }
        }
        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda nombre: nombre),
            patch.object(motor, "lanzar", return_value=(0, {"sesion": "hilo-reserva"}, "OK")) as lanzador,
        ):
            codigo, _, _ = motor._invocar_con_reservas(
                self.root,
                "artemisa",
                "task-dev",
                "T-DEM-0001",
                "completo",
                sesiones=sesiones,
                prompt_reanudacion="corto",
            )
        self.assertEqual(codigo, 0)
        self.assertIn("hilo-reserva", lanzador.call_args.args[0])
        self.assertEqual(lanzador.call_count, 1)

    def test_rechazo_hades_bloquea_si_pide_humano_explicitamente(self):
        self.tarea("T-DEM-0001", "completed")

        def fake_invocar(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            self.escribir(
                "docs/review/code_reviews/T-DEM-0001-code-review.md",
                "**Veredicto:** RECHAZADO\n- 🔴 **CRÍTICO** (para: humano): Falta credencial externa.\n",
            )
            return 0, {"modelos": {}, "duracion_s": 2}, "RECHAZADO"

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar),
            patch.object(motor, "avisar"),
        ):
            rc = motor.bucle(self.root, reintentos=2, espera_max=0)

        self.assertEqual(rc, 1)
        fm = motor.frontmatter(motor.fichero_de(self.root, "T-DEM-0001"))
        self.assertEqual(fm["status"], "blocked")
        self.assertEqual(fm["pendiente_de"], "humano")

    def test_pide_humano_detecta_solo_solicitud_explicita(self):
        self.assertTrue(motor.pide_humano("**Veredicto:** RECHAZADO\n- 🔴 (para: humano): Falta token.\n"))
        self.assertTrue(motor.pide_humano("**para:** humano\n"))
        self.assertFalse(motor.pide_humano("**Veredicto:** RECHAZADO\n- 🔴 (para: desarrollador): Falla test.\n"))
        self.assertFalse(motor.pide_humano("para: desarrollador|especificador|humano\n"))
        self.assertFalse(motor.pide_humano("```\npara: humano\n```\n"))

    def test_aviso_del_agente_aislado_se_comunica_sin_interrumpir_ni_crear_preguntas(self):
        iid = "T-DEM-0001"
        ficha = self.tarea(iid, "in_progress")
        antes = ficha.read_bytes()

        def simular(cmd, root, harness, **kwargs):
            with patch.dict(os.environ, kwargs["env"]):
                self.assertEqual(motor.main(["--root", str(root), "--avisar", iid, "Uso UTC", "Evita ambigüedad"]), 0)
                enviar.assert_not_called()
            return 0, {}, "Hecho"

        with (
            patch.dict(os.environ, ORQUESTAR_PASO=""),
            patch.object(motor, "buscar_ejecutable", return_value="codex"),
            patch.object(motor, "lanzar", side_effect=simular),
            patch.object(motor, "credenciales", return_value=("token-falso", ["123"])),
            patch.object(motor, "enviar", return_value=False) as enviar,
        ):
            codigo, datos, _ = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", iid, "Resuelve")
        self.assertEqual(codigo, 0)
        self.assertNotIn("intervencion", datos)
        enviar.assert_called_once()
        for fragmento in ("Aviso informativo", iid, "Uso UTC", "Evita ambigüedad"):
            self.assertIn(fragmento, enviar.call_args.args[2])
        self.assertEqual(antes, ficha.read_bytes())
        self.assertFalse((self.root / motor.intervencion.ARCHIVO).exists())

    def test_cambio_ordinario_conserva_el_registro_anterior_y_no_pide_permiso(self):
        ficha = self.tarea("T-DEM-0001")
        for estado, motivo in (("in_progress", "Se retoma el trabajo"), ("completed", "Validación en verde")):
            motor.intervencion._actualizar_estado_ficha(ficha, estado, nota=motivo, responsable="Artemisa")
        texto = ficha.read_text(encoding="utf-8")
        for fragmento in ("Artemisa", "in_progress", "Se retoma el trabajo", "completed", "Validación en verde"):
            self.assertIn(fragmento, texto)
        self.assertEqual(motor.frontmatter(ficha)["status"], "completed")
        self.assertFalse((self.root / motor.intervencion.ARCHIVO).exists())

    def test_preguntas_y_respuestas_humanas(self):
        ficha = self.tarea("T-DEM-0001", "in_progress")
        self.iniciar_git("release/v0.1")
        qid = motor.intervencion.solicitar(self.root, motor, "T-DEM-0001", "¿Usamos SQLite o Postgres?", "release/v0.1")
        self.assertEqual(qid, "Q-0001")
        self.assertEqual(motor.frontmatter(motor.fichero_de(self.root, "T-DEM-0001"))["status"], "blocked")
        self.assertIn("Q-0001", motor.intervencion.consulta(self.root))

        self.escribir("ajeno.txt", "cambio previo")
        self.git("add", "ajeno.txt")
        msg = motor.responder_pregunta(self.root, "123", "Q-0001 SQLite")
        self.assertIn("vuelve a planned", msg)
        self.assertEqual(motor.frontmatter(motor.fichero_de(self.root, "T-DEM-0001"))["status"], "planned")
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD"), ficha.relative_to(self.root).as_posix())
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "ajeno.txt")
        # Idempotencia al repetir respuesta
        anterior = self.git("rev-parse", "HEAD")
        self.assertIn("ya estaba respondida", motor.responder_pregunta(self.root, "123", "Q-0001 SQLite"))
        self.assertEqual(self.git("rev-parse", "HEAD"), anterior)

    def test_preguntas_legacy_con_tarea_id_son_retrocompatibles(self):
        self.tarea("T-AFN-0006", "blocked")
        self.iniciar_git("release/v0.1")
        (self.root / "orquestar_preguntas.json").write_text(
            json.dumps(
                [
                    {
                        "id": "Q-AFN-0006",
                        "tarea_id": "T-AFN-0006",
                        "pregunta": "¿Confirmas el despliegue?",
                        "rama": "release/v1.0",
                        "estado": "pendiente",
                    }
                ]
            ),
            encoding="utf-8",
        )
        listado = motor.intervencion.consulta(self.root)
        self.assertIn("Q-AFN-0006", listado)
        self.assertIn("T-AFN-0006", listado)
        self.assertEqual(
            motor.intervencion.solicitar(self.root, motor, "T-AFN-0006", "Otra"),
            "Q-AFN-0006",
        )
        ok, msg = motor.intervencion.responder(self.root, motor, "Q-AFN-0006", "Sí, adelante", "123")
        self.assertTrue(ok, msg)
        self.assertIn("T-AFN-0006 vuelve a planned", msg)
        self.assertEqual(motor.frontmatter(motor.fichero_de(self.root, "T-AFN-0006"))["status"], "planned")

    def test_preguntas_incorporadas_legacy_se_conservan_sin_reutilizarlas(self):
        iid = "T-DEM-0001"
        legacy = [
            {
                "id": "Q-DEM-0001",
                "tarea_id": iid,
                "pregunta": "¿Cómo proceder?",
                "estado": "incorporada",
                "respuesta": "Resuelto",
            },
            {"id": "Q-DEM-0002", "item_id": iid, "pregunta": "¿Continuar?", "estado": "incorporada", "respuesta": "sí"},
        ]
        registro = self.root / motor.intervencion.ARCHIVO
        original = json.dumps(legacy, ensure_ascii=False, indent=2).encode("utf-8")
        registro.write_bytes(original)
        self.assertEqual(motor.intervencion._cargar(self.root), legacy)
        self.assertEqual(motor.intervencion.consulta(self.root), "No hay preguntas humanas pendientes.")
        self.assertIsNone(motor.intervencion.pendiente_para(self.root, iid))
        self.assertEqual(motor.intervencion.respuestas_para(self.root, iid), [])
        self.assertIsNone(motor.intervencion._buscar_aprobacion(legacy, iid, ""))
        self.assertEqual(registro.read_bytes(), original)
        nueva, pendiente = motor.intervencion.aprobacion(self.root, iid, "publicar")
        self.assertTrue(pendiente)
        self.assertEqual(nueva["id"], "Q-0003")
        self.assertEqual(motor.intervencion._cargar(self.root)[:2], legacy)

        for invalida in (
            [*legacy, legacy[0]],
            [{**legacy[0], "respuesta": "  "}],
            [{**legacy[0], "respuesta": None}],
            [{**legacy[0], "accion": "publicar"}],
        ):
            with self.subTest(invalida=invalida):
                datos = json.dumps(invalida).encode("utf-8")
                registro.write_bytes(datos)
                with self.assertRaises(motor.intervencion.RegistroError):
                    motor.intervencion._cargar(self.root)
                self.assertEqual(registro.read_bytes(), datos)

    def test_supervisa_cada_quince_minutos_y_continua_una_hora_con_avances_en_disco(self):
        reloj = Mock()
        reloj.monotonic.return_value = 0
        proceso = Mock(stdout=io.BytesIO(), stderr=io.BytesIO(), returncode=0)
        proceso.poll.side_effect = lambda: None if reloj.monotonic() <= 3600 else 0

        def avanzar(_):
            reloj.monotonic.return_value += 900
            self.escribir("avance.py", f"paso = {reloj.monotonic()}")

        reloj.sleep.side_effect = avanzar
        with (
            patch.object(motor.perfiles, "time", reloj),
            patch.object(motor.perfiles, "_proceso_agrupado") as grupo,
            patch.object(motor.perfiles, "_terminar_arbol_proceso") as terminar,
        ):
            grupo.return_value.__enter__.return_value = proceso
            codigo, datos, _ = motor.lanzar(
                ["codex"], self.root, "codex", timeout=motor.TIMEOUT_PASO_S, inactividad=900
            )
        self.assertEqual(codigo, 0)
        self.assertGreater(datos["duracion_s"], 3600)
        terminar.assert_not_called()
        eventos = motor.leer_metricas(self.root)
        self.assertEqual([x["transcurrido_s"] for x in eventos], [900, 1800, 2700, 3600])
        self.assertTrue(all(x["decision"] == "continuar" and x["cambios"] for x in eventos))

    def test_supervision_corta_bucle_con_salida_y_comandos_repetidos(self):
        programa = (
            "import json,time,sys\n"
            "for i in range(500):\n"
            " print(json.dumps({'type':'item.completed','item':{'type':'command_execution',"
            "'id':i,'command':'test','exit_code':0}}),flush=True)\n"
            " print('latido',i,file=sys.stderr,flush=True)\n"
            " time.sleep(0.01)\n"
        )
        with patch.object(motor.supervision, "INTERVALO_S", 0.4):
            codigo, datos, _ = motor.lanzar(
                [sys.executable, "-c", programa], self.root, "codex", timeout=4, inactividad=2
            )
        self.assertEqual(codigo, 124)
        self.assertTrue(datos["sin_progreso"])
        eventos = motor.leer_metricas(self.root)
        self.assertEqual(eventos[-1]["diagnostico"], "sin_progreso")
        self.assertTrue(eventos[-1]["actividad"])
        self.assertEqual(eventos[-1]["decision"], "interrumpir")
        self.assertTrue(any(x["operaciones_nuevas"] == 1 for x in eventos))

    def test_supervision_lectura_ignora_ids_y_distingue_operaciones_nuevas(self):
        for evento in (
            lambda ruta: {
                "type": "item.completed",
                "item": {"type": "mcp_tool_call", "tool": "leer", "arguments": {"ruta": ruta}},
            },
            lambda ruta: {
                "type": "assistant",
                "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": ruta}}]},
            },
            lambda ruta: {"event": "step_update", "step_update": {"tool": "read_file", "path": ruta}},
        ):
            progreso = motor.supervision.Progreso(lambda: None)
            for idx, (ruta, esperado) in enumerate([("a", True), ("a", False), ("b", True), ("a", False)]):
                progreso.observar({"id": idx, **evento(ruta)})
                self.assertEqual(progreso.evaluar()["progreso"], esperado)

    def test_agente_reintenta_solo_mientras_cambia_la_huella_y_avisa_una_vez(self):
        self.enterContext(patch.object(motor.inventario, "comprobar_trabajo", return_value="release/v0.1"))

        def ejecutar(cmd, root, arnes, **kw):
            if lanzar.call_count == 2:
                self.escribir("avance.py", "x = 2")
            return 1, {"sesion": "hilo-1"}, f"HTTP 503 request {lanzar.call_count}"

        with (
            patch.object(motor, "buscar_ejecutable", return_value="agy"),
            patch.object(motor, "lanzar", side_effect=ejecutar) as lanzar,
            patch.object(motor, "avisar") as aviso,
            patch.object(motor, "_dormir_con_espera", side_effect=AssertionError("espera técnica")),
        ):
            self.assertEqual(motor.main(["--root", str(self.root), "--agente", "artemisa", "--prompt", "continúa"]), 1)
        self.assertEqual(lanzar.call_count, 3)
        self.assertIn("hilo-1", lanzar.call_args.args[0])
        aviso.assert_called_once()
        self.assertIn("fallo repetido", aviso.call_args.args[-1])
        eventos = motor.leer_metricas(self.root)
        self.assertEqual([x["decision"] for x in eventos], ["reintentar", "reintentar", "parar"])

    def test_agente_bloqueado_no_prueba_reservas_ni_reintenta(self):
        self.enterContext(patch.object(motor.inventario, "comprobar_trabajo", return_value="release/v0.1"))
        self.escribir("orchestration.json", '{"artemisa":{"harness":"agy","reserva":[{"harness":"codex"}]}}')
        for codigo, salida in [(1, "401 token caducado"), (0, "pendiente_de: humano. Falta elegir región")]:
            with (
                patch.object(motor, "buscar_ejecutable", side_effect=lambda exe: exe),
                patch.object(motor, "lanzar", return_value=(codigo, {}, salida)) as lanzar,
                patch.object(motor, "avisar") as aviso,
            ):
                self.assertEqual(motor.agente(self.root, "artemisa", "prueba"), 1)
                lanzar.assert_called_once()
                aviso.assert_called_once()
                self.assertIn(salida, aviso.call_args.args[-1])
                self.assertEqual(motor.leer_metricas(self.root)[-1]["diagnostico"], "intervencion")

    def test_plazos_explicitos_del_perfil_proyecto_y_entorno(self):
        plazos = motor.perfiles.plazos_arnes
        with patch.dict(motor.os.environ, ORQUESTAR_TIMEOUT_S="1200", ORQUESTAR_INACTIVIDAD_S="80"):
            self.assertEqual(plazos({}, {}), (1200, 80))
            proyecto = {"timeout_s": 2700, "inactividad_s": 120}
            self.assertEqual(plazos({}, proyecto), (2700, 120))
            self.assertEqual(plazos({"timeout_s": 0, "inactividad_s": 60}, proyecto), (None, 60))

    def test_parar_inhibe_reintentos_y_reservas(self):
        self.escribir("orchestration.json", '{"artemisa":{"harness":"agy","reserva":[{"harness":"codex"}]}}')
        self.tarea("T-DEM-0001")

        def detener(*args, **kwargs):
            (self.root / motor.PARADA).touch()
            return 1, {}, "HTTP 503"

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda exe: exe),
            patch.object(motor, "lanzar", side_effect=detener) as lanzar,
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "avisar") as aviso,
        ):
            self.assertEqual(motor.bucle(self.root), 0)
        lanzar.assert_called_once()
        aviso.assert_not_called()
        self.assertEqual(motor.leer_metricas(self.root)[-1]["diagnostico"], "parada_solicitada")
        self.assertFalse((self.root / motor.PARADA).exists())

    def test_lanzar_timeout_devuelve_124_y_corta_proceso(self):
        # Bajo carga, el arranque del intérprete puede consumir por sí solo 400 ms.
        cmd = [sys.executable, "-I", "-S", "-c", "import time; print('inicio', flush=True); time.sleep(30)"]
        cod, m, sal = motor.lanzar(cmd, self.root, "agy", timeout=1.5, gracia_cierre=0.05)
        self.assertEqual(cod, 124)
        self.assertTrue(m.get("timeout"))
        self.assertIn("inicio", sal)

    def test_huella_producto_detecta_cambios_en_skills_orquestar_e_ignora_estado_raiz(self):
        self.escribir("skills/orquestar/orquestar.py", "V = 1\n")
        h1 = motor.huella_producto(self.root)
        # Archivos efímeros de estado en raíz NO alteran la huella
        self.escribir("orquestar.log", "linea\n")
        self.escribir("orquestar_metricas.jsonl", "{}\n")
        self.assertEqual(motor.huella_producto(self.root), h1)
        # Editar skills/orquestar/orquestar.py SÍ altera la huella
        self.escribir("skills/orquestar/orquestar.py", "V = 2\n")
        self.assertNotEqual(motor.huella_producto(self.root), h1)

    def test_cli_agentes_metricas_version_filtro_y_rol_explicito_hades(self):
        self.enterContext(patch.object(motor.inventario, "comprobar_trabajo", return_value="release/v0.1"))
        self.escribir(
            "orchestration.json",
            json.dumps(
                {
                    "atenea": {"harness": "agy", "model": "m-atenea"},
                    "hades": {"harness": "codex", "model": "m-hades"},
                }
            ),
        )
        out = io.StringIO()
        with patch.object(sys, "stdout", out):
            self.assertEqual(motor.main(["--root", str(self.root), "--agentes"]), 0)
            self.assertEqual(motor.main(["--root", str(self.root), "--metrics", "--version-filtro", "v0.1"]), 0)
        self.assertIn("m-hades", out.getvalue())

        # --agente hades usa el perfil de hades incluso si ORQUESTAR_PASO=task-dev
        captura = {}

        def fake_lanzar(cmd, root, harness, **kw):
            captura["cmd"] = cmd
            captura["harness"] = harness
            captura["entrada"] = kw.get("entrada")
            return 0, {"modelos": {}, "duracion_s": 1}, "**Veredicto:** APROBADO"

        with (
            patch.dict(motor.os.environ, {"ORQUESTAR_PASO": "task-dev"}, clear=False),
            patch.object(motor, "buscar_ejecutable", return_value="codex-bin"),
            patch.object(motor, "lanzar", side_effect=fake_lanzar),
        ):
            self.assertEqual(motor.agente(self.root, "hades", "Revisa T-DEM-0001"), 0)
        self.assertEqual(captura["harness"], "codex")
        self.assertIn("m-hades", captura["cmd"])
        self.assertIn("Revisa T-DEM-0001", captura["entrada"])

    def test_revisar_version_crea_revision_md_y_detecta_arquitectura_rechazada(self):
        self.tarea("T-DEM-0001", "completed")
        self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")

        # Un informe de arquitectura RECHAZADO pasa a resolver-version en vez de parar en seco
        self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** RECHAZADO\n")
        with patch.object(motor, "git", return_value="release/v0.1"):
            est = motor.estado(self.root)
        self.assertEqual(est, ("PASO", "resolver-version", "v0.1", "release/v0.1"))

        # Al aprobar revisar-version, se genera automáticamente v0.1-revision.md
        (self.root / "docs/review/versions/v0.1-arquitectura.md").unlink()
        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(
                motor,
                "_invocar_con_reservas",
                return_value=(0, {"modelos": {}, "duracion_s": 1}, "**Veredicto:** APROBADO\nTodo limpio.\n"),
            ),
            patch.object(motor, "avisar"),
        ):
            self.assertEqual(motor.bucle(self.root, espera_max=0), 0)
        self.assertTrue((self.root / "docs/review/versions/v0.1-revision.md").is_file())

    def test_revisar_version_rechazada_resuelve_autonomamente_y_registra_deuda(self):
        self.escribir("app.py", "V = 1\n")
        self.tarea("T-DEM-0001", "completed")
        self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
        self.iniciar_git("release/v0.1")
        pasos = []
        resumen = self.root / "docs/review/versions/v0.1-revision.md"
        enlace = "[Revisión transversal](v0.1-arquitectura.md)"

        def fake_invocar(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            pasos.append((rol, paso, iid))
            if paso == "revisar-version" and len([p for p in pasos if p[1] == "revisar-version"]) == 1:
                self.escribir(
                    "docs/review/versions/v0.1-arquitectura.md",
                    "**Veredicto:** RECHAZADO\n\n"
                    "### 🟠 H-01 · Falta validación en app.py\n"
                    "- **para:** desarrollador\n"
                    "- **destino:** resolver\n\n"
                    "### 🟡 H-02 · Refactorizar helper secundario\n"
                    "- **Severidad:** 🟡 MEDIA · `destino: registrar`\n"
                    "- **Detalle:** Conviene extraer helper en otro ciclo.\n\n"
                    "### 🔵 H-03 · Detalle tipográfico menor\n"
                    "- **Severidad:** 🔵 BAJA · `destino: descartar`\n",
                )
                return 0, {"modelos": {}, "duracion_s": 1}, "RECHAZADO"
            if paso == "resolver-version":
                texto = resumen.read_text(encoding="utf-8")
                self.assertIn(enlace, texto)
                self.assertNotIn("aprobada", texto)
                self.escribir("app.py", "V = 2\n")
                return 0, {"modelos": {}, "duracion_s": 1}, "Resuelto"
            self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\nSin hallazgos.\n")
            return 0, {"modelos": {}, "duracion_s": 1}, "APROBADO"

        with (
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar),
            patch.object(motor, "avisar"),
        ):
            rc = motor.bucle(self.root, espera_max=0)

        self.assertEqual(rc, 0)
        self.assertIn(enlace, resumen.read_text(encoding="utf-8"))
        self.assertEqual(
            pasos,
            [
                ("hades", "revisar-version", "v0.1"),
                ("artemisa", "resolver-version", "v0.1"),
                ("hades", "revisar-version", "v0.1"),
            ],
        )
        # Solo H-02 (destino: registrar) genera deuda en backlog sin versión; H-03 se descarta
        bugs = [i for i in motor.backlog(self.root) if i["id"].startswith("B-")]
        self.assertEqual(len(bugs), 1)
        self.assertEqual(bugs[0]["status"], "backlog")
        self.assertEqual(bugs[0]["version"], "")
        self.assertIn("Refactorizar helper secundario", bugs[0]["title"])
        self.assertIn("B-DEM-0001", self.git("ls-tree", "-r", "--name-only", "HEAD"))

    def test_revision_anterior_solo_sustituye_la_linea_generada_y_conserva_notas(self):
        anterior = "- Revisión transversal aprobada en `docs/review/versions/v0.1-arquitectura.md`.".encode()
        resumen = self.escribir("docs/review/versions/v0.1-revision.md", "")
        inicio = "\ufeff# Notas\r\n\r\n## Validación funcional\r\n".encode()
        notas = "\r\n- Anotación manual sin salto final".encode()
        resumen.write_bytes(inicio + anterior + notas)
        for veredicto in ("RECHAZADO", "APROBADO"):
            with patch.object(motor, "_invocar_supervisado", return_value=(0, {}, f"**Veredicto:** {veredicto}")):
                motor._ejecutar_revision_directa(self.root, "revisar-version", "v0.1", "release/v0.1")
            self.assertEqual(
                resumen.read_bytes(), inicio + "- [Revisión transversal](v0.1-arquitectura.md)".encode() + notas
            )

    def test_revisar_version_escala_con_preguntar_y_reanuda_tras_respuesta(self):
        self.escribir("app.py", "V = 1\n")
        self.tarea("T-DEM-0001", "completed")
        self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")

        def invocar_con_pregunta(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            if paso == "revisar-version":
                self.escribir(
                    "docs/review/versions/v0.1-arquitectura.md",
                    "**Veredicto:** RECHAZADO\n- 🟠 (para: desarrollador): Definir política de compatibilidad.\n",
                )
                return 0, {"modelos": {}, "duracion_s": 1}, "RECHAZADO"
            if paso == "resolver-version":
                motor.intervencion.solicitar(
                    self.root, motor, "v0.1", "¿Mantenemos compatibilidad con v0?", "release/v0.1"
                )
                return 0, {"modelos": {}, "duracion_s": 1}, "Pregunta registrada"
            return 0, {"modelos": {}, "duracion_s": 1}, "OK"

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=invocar_con_pregunta),
            patch.object(motor, "avisar"),
        ):
            rc = motor.bucle(self.root, espera_max=0)

        self.assertEqual(rc, 1)
        self.assertIn("Q-0001", motor.intervencion.consulta(self.root))
        with patch.object(motor, "git", return_value="release/v0.1"):
            self.assertEqual(motor.estado(self.root)[0], "PARAR")

        # Al responder, se desbloquea y el prompt de resolver-version incluye la decisión humana
        msg = motor.responder_pregunta(self.root, "123", "Q-0001 Sí, mantener compatibilidad")
        self.assertIn("Q-0001", msg)
        with patch.object(motor, "git", return_value="release/v0.1"):
            self.assertEqual(motor.estado(self.root), ("PASO", "resolver-version", "v0.1", "release/v0.1"))
        self.assertIn("Sí, mantener compatibilidad", motor.construir_prompt_paso(self.root, "resolver-version", "v0.1"))

        def invocar_tras_respuesta(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            if paso == "resolver-version":
                self.escribir("app.py", "V = 2\n")
                return 0, {"modelos": {}, "duracion_s": 1}, "Aplicada decisión"
            self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\n")
            return 0, {"modelos": {}, "duracion_s": 1}, "APROBADO"

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=invocar_tras_respuesta),
            patch.object(motor, "avisar"),
        ):
            self.assertEqual(motor.bucle(self.root, espera_max=0), 0)

    def test_revisar_version_respeta_limite_de_rondas(self):
        self.escribir("app.py", "V = 1\n")
        self.tarea("T-DEM-0001", "completed")
        self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
        contador = {"rev": 0, "res": 0}

        def invocar_siempre_rechaza(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            if paso == "revisar-version":
                contador["rev"] += 1
                self.escribir(
                    "docs/review/versions/v0.1-arquitectura.md",
                    f"**Veredicto:** RECHAZADO\n- 🔴 (para: desarrollador): Fallo ronda {contador['rev']}.\n",
                )
                return 0, {"modelos": {}, "duracion_s": 1}, "RECHAZADO"
            contador["res"] += 1
            self.escribir("app.py", f"V = {contador['res'] + 1}\n")
            return 0, {"modelos": {}, "duracion_s": 1}, "Intento"

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=invocar_siempre_rechaza),
            patch.object(motor, "avisar"),
        ):
            rc = motor.bucle(self.root, espera_max=0, max_rondas_version=2)

        self.assertEqual(rc, 1)
        self.assertEqual(contador["res"], 2)
        self.assertEqual(contador["rev"], 3)

    def test_bucle_primer_plano_escribe_orquestar_log_sin_duplicar_si_ya_redirigido(self):
        import contextlib

        self.tarea("T-DEM-0001", "completed")
        buf = io.StringIO()
        with (
            patch.object(motor, "git", return_value="main"),
            patch.object(motor, "avisar"),
            contextlib.redirect_stdout(buf),
        ):
            rc = motor.bucle(self.root, espera_max=0)
            self.assertIs(sys.stdout, buf)
        self.assertEqual(rc, 0)
        self.assertIn("[orquestar] FIN:", buf.getvalue())
        log_path = self.root / motor.LOG
        self.assertTrue(log_path.is_file())
        self.assertIn("[orquestar] FIN:", log_path.read_text(encoding="utf-8"))

        # Si stdout ya apunta a orquestar.log (como en --fondo), no se duplica la salida
        log_path.write_text("", encoding="utf-8")
        with log_path.open("a", encoding="utf-8") as fh, contextlib.redirect_stdout(fh):
            with motor._salida_con_log(self.root):
                print("linea-unica", flush=True)
            self.assertIs(sys.stdout, fh)
        self.assertEqual(log_path.read_text(encoding="utf-8").splitlines(), ["linea-unica"])

        # Si el pipe stdout se cierra o falla al codificar, _DuplicadorSalida sigue escribiendo en orquestar.log
        class PipeRoto:
            def write(self, _):
                raise BrokenPipeError("pipe cerrado")

            def flush(self):
                raise BrokenPipeError("pipe cerrado")

        log_path.write_text("", encoding="utf-8")
        roto = PipeRoto()
        with contextlib.redirect_stdout(roto):
            with motor._salida_con_log(self.root):
                print("sobrevive-pipe-roto 🚀", flush=True)
            self.assertIs(sys.stdout, roto)
        self.assertIn("sobrevive-pipe-roto 🚀", log_path.read_text(encoding="utf-8"))

    def test_pid_huerfano_se_diagnostica_en_parte_y_estado_y_excepcion_avisa(self):
        import contextlib

        (self.root / motor.PID).write_text("99999999", encoding="utf-8")
        (self.root / motor.ESPERA).write_text(
            '{"hasta": "2099-01-01T00:00:00+00:00", "motivo": "cuota"}', encoding="utf-8"
        )
        with patch.object(motor, "pid_vivo", return_value=None):
            resumen = motor.parte(self.root)
            self.assertIn("caído (pid 99999999 terminó inesperadamente)", resumen)
            self.assertNotIn("esperando", resumen)

            salida_cli = io.StringIO()
            with contextlib.redirect_stdout(salida_cli):
                rc = motor.main(["--root", str(self.root), "--estado"])
            self.assertEqual(rc, 0)
            self.assertIn("AVISO: bucle caído (pid 99999999 terminó inesperadamente)", salida_cli.getvalue())

        (self.root / motor.PID).unlink(missing_ok=True)
        (self.root / motor.ESPERA).unlink(missing_ok=True)

        # Excepción inesperada en bucle() avisa por canal 'error' incluso con stdout roto y limpia orquestar.pid
        class StdoutRoto:
            def write(self, _):
                raise OSError("broken stdout")

            def flush(self):
                raise OSError("broken stdout")

        with (
            patch.object(motor, "estado", side_effect=RuntimeError("boom")),
            patch.object(motor, "avisar") as mock_avisar,
            contextlib.redirect_stdout(StdoutRoto()),
        ):
            with self.assertRaisesRegex(RuntimeError, "boom"):
                motor.bucle(self.root, espera_max=0)
        mock_avisar.assert_called_once()
        self.assertEqual(mock_avisar.call_args.args[1], "error")
        self.assertIn("boom", mock_avisar.call_args.args[2])
        self.assertFalse((self.root / motor.PID).exists())

    def test_skill_orquestar_instruye_demonio_sin_fondo_para_agentes_ia(self):
        skill_txt = motor.SKILL.read_text(encoding="utf-8")
        self.assertIn("sin `--fondo`", skill_txt)
        self.assertIn("IsDaemon", skill_txt)
        self.assertIn("run_in_background", skill_txt)

    def test_stream_json_tres_arneses_y_gracia_post_json_con_nieto_heredando_stdout(self):
        import time

        self.assertIn("stream-json", motor.ARNESES["claude"])
        self.assertIn("--verbose", motor.ARNESES["claude"])
        self.assertIn("stream-json", motor.ARNESES["agy"])
        self.assertIn("stream-json", motor.base_comando_agente("claude", "x"))
        self.assertIn("stream-json", motor.base_comando_agente("agy", "x"))

        # AGY stream-json: no duplica tokens de step_update y extrae resultado + sesión
        salida_agy = "\n".join(
            [
                '{"event":"init","conversation_id":"conv-agy-1"}',
                '{"event":"step_update","step_update":{"usage":{"input_tokens":500,"output_tokens":10}}}',
                '{"event":"result","result":{"conversation_id":"conv-agy-1","status":"SUCCESS","response":"Hecho AGY","num_turns":2,"usage":{"input_tokens":500,"output_tokens":10,"thinking_tokens":5,"cache_read_tokens":100}}}',
            ]
        )
        m_agy, txt_agy = motor.perfiles._parsear_salida_json(salida_agy, "agy", modelo_hint="gemini-4-carbon")
        self.assertEqual(txt_agy, "Hecho AGY")
        self.assertEqual(m_agy["sesion"], "conv-agy-1")
        self.assertEqual(m_agy["turnos"], 2)
        self.assertEqual(
            m_agy["modelos"]["gemini-4-carbon"],
            {"entrada": 500, "salida": 10, "cache_leida": 100, "razonamiento": 5},
        )

        # Claude stream-json: toma el texto final de type=result sin duplicar bloques assistant intermedios
        salida_claude = "\n".join(
            [
                '{"type":"system","subtype":"init","session_id":"sess-cl-1"}',
                '{"type":"assistant","message":{"content":[{"type":"text","text":"Pensando..."}]}}',
                '{"type":"result","is_error":false,"result":"Hecho Claude","session_id":"sess-cl-1","num_turns":1,"modelUsage":{"claude-opus":{"inputTokens":200,"outputTokens":30}}}',
            ]
        )
        m_cl, txt_cl = motor.perfiles._parsear_salida_json(salida_claude, "claude")
        self.assertEqual(txt_cl, "Hecho Claude")
        self.assertEqual(m_cl["sesion"], "sess-cl-1")
        self.assertEqual(m_cl["modelos"]["claude-opus"]["entrada"], 200)

        # Codex turn.failed extrae mensaje de error para detección de cuota
        salida_err = '{"type":"turn.failed","error":{"message":"429 rate limit, resets in 45s"}}'
        m_err, txt_err = motor.perfiles._parsear_salida_json(salida_err, "codex")
        self.assertTrue(m_err["error"])
        self.assertEqual(motor.espera_cuota(txt_err), 45)

        # Subproceso real que emite turn.completed de Codex, lanza un nieto que hereda stdout y sale:
        # lanzar() debe retornar éxito tras gracia corta y terminar al nieto (Job Object / grupo)
        pid_nieto_file = self.root / "nieto.pid"
        script_padre = self.root / "padre_codex.py"
        script_padre.write_text(
            "import pathlib, subprocess, sys\n"
            f"nieto = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])  # hereda stdout\n"
            f"pathlib.Path({str(pid_nieto_file)!r}).write_text(str(nieto.pid), encoding='utf-8')\n"
            'print(\'{"type":"item.completed","item":{"type":"agent_message","text":"Tarea lista"}}\', flush=True)\n'
            'print(\'{"type":"turn.completed","usage":{"input_tokens":120,"output_tokens":40,"cached_input_tokens":10}}\', flush=True)\n',
            encoding="utf-8",
        )
        t0 = time.monotonic()
        cod, m, sal = motor.lanzar(
            [sys.executable, str(script_padre)], self.root, "codex", timeout=5.0, gracia_cierre=0.15, modelo="gpt-6.1"
        )
        transcurrido = time.monotonic() - t0
        self.assertEqual(cod, 0)
        self.assertLess(transcurrido, 4.0)
        self.assertTrue(m.get("cierre_forzado"))
        self.assertEqual(sal, "Tarea lista")
        self.assertEqual(m["modelos"]["gpt-6.1"]["entrada"], 120)
        # Verificar que el nieto ya no está vivo
        self.assertIsNone(motor.pid_vivo(self.root, "nieto.pid"))

    def test_watchdog_inactividad_corta_silencio_y_conmuta_a_reserva_salvo_completada(self):
        import time

        self.assertEqual(motor.resolver_plazo(None, 900), 900)
        self.assertIsNone(motor.resolver_plazo(0, 900))
        self.assertIsNone(motor.resolver_plazo(-5, 900))
        self.assertEqual(motor.resolver_plazo("nan", 900), 900)
        self.assertEqual(motor.resolver_plazo("inf", 900), 900)

        # Subproceso que emite un evento inicial y queda congelado en silencio
        cmd = [
            sys.executable,
            "-c",
            'import time; print(\'{"type":"turn.started"}\', flush=True); time.sleep(30)',
        ]
        t0 = time.monotonic()
        cod, m, _ = motor.lanzar(cmd, self.root, "codex", timeout=10.0, inactividad=0.25, gracia_cierre=0.05)
        self.assertEqual(cod, 124)
        self.assertLess(time.monotonic() - t0, 4.0)
        self.assertTrue(m.get("timeout"))
        self.assertTrue(m.get("inactividad"))

        # _invocar_con_reservas conmuta de codex (colgado 124) a reserva agy
        self.escribir(
            "orchestration.json",
            json.dumps(
                {
                    "artemisa": {
                        "harness": "codex",
                        "model": "gpt-colgado",
                        "reserva": [{"harness": "agy", "model": "gemini-rescate"}],
                    }
                }
            ),
        )
        self.tarea("T-DEM-0001", "planned")
        intentos = []

        def fake_lanzar(cmd_arg, root_arg, harness_arg, **kw):
            intentos.append((harness_arg, kw.get("timeout"), kw.get("inactividad")))
            if harness_arg == "codex":
                return 124, {"duracion_s": 5, "timeout": True, "inactividad": True, "modelos": {}}, ""
            return 0, {"duracion_s": 3, "modelos": {"gemini-rescate": {"entrada": 50, "salida": 10}}}, "Resuelto"

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_lanzar),
        ):
            cod_r, m_r, sal_r = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", "T-DEM-0001", "haz T1")

        self.assertEqual(cod_r, 0)
        self.assertEqual([x[0] for x in intentos], ["codex", "agy"])
        self.assertIsNone(intentos[0][1])
        self.assertEqual(intentos[0][2], motor.INACTIVIDAD_PASO_S)
        self.assertEqual(m_r["modelo"], "gemini-rescate")
        self.assertEqual(sal_r, "Resuelto")
        filas = motor.leer_metricas(self.root)
        self.assertTrue(
            any(f.get("arnes") == "codex" and f.get("codigo") == 124 and f.get("inactividad") for f in filas)
        )

        # Una entrega parcial detiene las reservas sin convertir un timeout en éxito.
        intentos.clear()
        self.iniciar_git("release/v0.1")
        motor.excluir(self.root)

        def fake_lanzar_completada(cmd_arg, root_arg, harness_arg, **kw):
            intentos.append(harness_arg)
            self.tarea("T-DEM-0001", "completed")
            return 124, {"duracion_s": 5, "timeout": True, "modelos": {}}, ""

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_lanzar_completada),
        ):
            cod_ok, _, _ = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", "T-DEM-0001", "haz T1")
        self.assertEqual(cod_ok, 124)
        self.assertEqual(intentos, ["codex"])

    def test_cuota_sin_hora_usa_sondeo_300s_configurable_y_formato_compuesto_hms(self):
        self.assertEqual(motor.espera_cuota("429 rate limit: Resets in 56h48m9s"), 56 * 3600 + 48 * 60 + 9)
        self.assertEqual(motor.espera_cuota("429 retry after soon, resets in 45s"), 45)
        self.assertEqual(motor.espera_cuota("Your workspace is out of credits."), 300)

        d_def = motor.fallo_cuota(self.root, "codex", "gpt-6.1", "429 usage limit reached")
        self.assertEqual(d_def["cuota_espera_s"], 300)
        self.assertTrue(d_def["cuota_supuesta"])

        self.escribir("orchestration.json", json.dumps({"cuota_reintento_s": 120}))
        d_cfg = motor.fallo_cuota(self.root, "codex", "gpt-6.1", "429 usage limit reached")
        self.assertEqual(d_cfg["cuota_espera_s"], 120)
        self.assertTrue(d_cfg["cuota_supuesta"])

        d_real = motor.fallo_cuota(self.root, "codex", "gpt-6.1", "429 resets in 10m")
        self.assertEqual(d_real["cuota_espera_s"], 600)
        self.assertFalse(d_real["cuota_supuesta"])

    def test_fallo_tecnico_prueba_reservas_y_bucle_reintenta_sin_esperar_ni_bloquear_ficha(self):
        self.enterContext(patch.object(motor.inventario, "comprobar_trabajo", return_value="release/v0.1"))
        # 1. Cualquier fallo técnico (p. ej. 503 red) en _invocar_con_reservas prueba la reserva
        self.escribir(
            "orchestration.json",
            json.dumps(
                {
                    "esperas_reintento_s": [1, 2],
                    "artemisa": {
                        "harness": "codex",
                        "model": "gpt-primario",
                        "reserva": [{"harness": "agy", "model": "gemini-reserva"}],
                    },
                }
            ),
        )
        self.tarea("T-DEM-0001", "planned")
        llamados = []

        def fake_lanzar_503(cmd, root, harness, **kw):
            llamados.append(harness)
            if harness == "codex":
                return 1, {"duracion_s": 1, "modelos": {}, "sesion": "s-principal"}, "HTTP 503 Service Unavailable"
            return 0, {"duracion_s": 2, "modelos": {"gemini-reserva": {"entrada": 10, "salida": 5}}}, "Hecho"

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_lanzar_503),
        ):
            cod, m, _ = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", "T-DEM-0001", "haz T1")
        self.assertEqual(cod, 0)
        self.assertEqual(llamados, ["codex", "agy"])
        self.assertEqual(m["modelo"], "gemini-reserva")

        # 2. En bucle(): dos fallos diferentes en task-dev y uno en revisar-version se recuperan de inmediato,
        # NO bloquean la ficha, NO ensucian {v}-revision.md y NO queman max_pasos=3 (exactamente 3 pasos reales)
        esperas_registradas = []
        ronda = {"dev": 0, "rev_ver": 0}

        def fake_dormir(root, seg, motivo):
            esperas_registradas.append((seg, motivo))
            return True

        def fake_invocar_transitorio(root, rol, paso, iid, prompt, cmd_override=None, **kw):
            if paso == "task-dev":
                ronda["dev"] += 1
                if ronda["dev"] <= 2:
                    return 1, {"modelos": {}, "duracion_s": 1, "fallo_arnes": True}, f"HTTP {500 + ronda['dev']}"
                self.tarea("T-DEM-0001", "completed")
                return 0, {"modelos": {}, "duracion_s": 2}, "Completada al recuperar red"
            if paso == "revisar-tarea":
                self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
                return 0, {"modelos": {}, "duracion_s": 1}, "APROBADO"
            ronda["rev_ver"] += 1
            if ronda["rev_ver"] == 1:
                return 1, {"modelos": {}, "duracion_s": 1, "fallo_arnes": True}, "Hades 503 transitorio"
            self.assertFalse((root / "docs/review/versions/v0.1-revision.md").exists())
            self.escribir("docs/review/versions/v0.1-arquitectura.md", "**Veredicto:** APROBADO\n")
            return 0, {"modelos": {}, "duracion_s": 1}, "APROBADO"

        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(motor, "_invocar_con_reservas", side_effect=fake_invocar_transitorio),
            patch.object(motor, "_dormir_con_espera", side_effect=fake_dormir),
            patch.object(motor, "avisar"),
        ):
            rc = motor.bucle(self.root, reintentos=1, max_pasos=3, espera_max=0, reintentos_arnes=3)

        self.assertEqual(rc, 0)
        self.assertEqual(esperas_registradas, [])
        self.assertEqual(ronda, {"dev": 3, "rev_ver": 2})
        self.assertEqual(motor.frontmatter(motor.fichero_de(self.root, "T-DEM-0001"))["status"], "completed")

        # 3. [primario 503, reserva 429] no duplica métricas; [429, acceso_denegado] es simétrico -> 75;
        # y estricto: true no conmuta a reserva ante fallo técnico != 124
        (self.root / motor.METRICAS).unlink(missing_ok=True)
        self.tarea("T-DEM-0003", "planned")

        def fake_503_429(cmd, root, harness, **kw):
            if harness == "codex":
                return 1, {"duracion_s": 1, "modelos": {"gpt-primario": {"entrada": 77, "salida": 11}}}, "HTTP 503"
            return 1, {"duracion_s": 1, "modelos": {}}, "429 rate limit resets in 60s"

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_503_429),
        ):
            self.assertEqual(motor.agente(self.root, "artemisa", "prueba metricas", reintentos_arnes=0), 1)
        filas_503 = [f for f in motor.leer_metricas(self.root) if f.get("arnes") == "codex"]
        self.assertEqual(len(filas_503), 1)

        (self.root / motor.METRICAS).unlink(missing_ok=True)
        self.escribir(
            "orchestration.json",
            json.dumps(
                {
                    "artemisa": {
                        "harness": "codex",
                        "model": "gpt-cuota",
                        "reserva": [{"harness": "claude", "model": "claude-den"}],
                    }
                }
            ),
        )

        def fake_cuota_den(cmd, root, harness, **kw):
            if harness == "codex":
                return 1, {"duracion_s": 1, "modelos": {}}, "429 rate limit resets in 90s"
            return 1, {"duracion_s": 1, "modelos": {}}, "Your organization has disabled Claude subscription access"

        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(motor, "lanzar", side_effect=fake_cuota_den),
        ):
            cod_sim, m_sim, _ = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", "T-DEM-0003", "haz")
        self.assertEqual(cod_sim, 75)
        self.assertTrue(m_sim.get("sin_cuota"))

        self.tarea(
            "T-DEM-0004",
            "planned",
            extra='perfil: {"harness": "codex", "model": "gpt-fijo", "estricto": true}\n',
        )
        invocados_estricto = []
        with (
            patch.object(motor, "buscar_ejecutable", side_effect=lambda x: x),
            patch.object(
                motor,
                "lanzar",
                side_effect=lambda c, r, h, **kw: invocados_estricto.append(h) or (1, {"modelos": {}}, "HTTP 500"),
            ),
        ):
            cod_est, _, _ = motor._invocar_con_reservas(self.root, "artemisa", "task-dev", "T-DEM-0004", "haz")
        self.assertEqual(cod_est, 1)
        self.assertEqual(invocados_estricto, ["codex"])

        # 4. Parada cooperativa con orquestar.parar durante _dormir_con_espera termina con código 0
        (self.root / motor.PARADA).touch()
        self.assertFalse(motor._dormir_con_espera(self.root, 30, "reintento técnico 1/3"))
        self.assertFalse((self.root / motor.ESPERA).exists())
        (self.root / motor.PARADA).unlink(missing_ok=True)

        # 5. Si agota reintentos_arnes, para con código 1, incluye cola de error en avisar y NO bloquea la ficha
        self.tarea("T-DEM-0002", "planned")
        avisos = []
        with (
            patch.object(motor, "git", return_value="release/v0.1"),
            patch.object(
                motor,
                "_invocar_con_reservas",
                return_value=(1, {"modelos": {}, "duracion_s": 1}, "401 token caducado"),
            ),
            patch.object(motor, "_dormir_con_espera", return_value=True),
            patch.object(motor, "avisar", side_effect=lambda r, ev, msg: avisos.append((ev, msg))),
        ):
            rc_fin = motor.bucle(self.root, reintentos=1, espera_max=0, reintentos_arnes=1)

        self.assertEqual(rc_fin, 1)
        self.assertEqual(motor.frontmatter(motor.fichero_de(self.root, "T-DEM-0002"))["status"], "planned")
        self.assertTrue(any(ev == "error" and "401 token caducado" in msg for ev, msg in avisos))


if __name__ == "__main__":
    unittest.main()
