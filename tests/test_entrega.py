"""Permisos de los lanzadores y entregas sobre repositorios Git locales."""

import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from adevv import entrega, revisiones
from tests.test_orquestar import motor


class EntregaTests(unittest.TestCase):
    iid = "T-DEM-0045"
    rama = "hotfix/v1.3.11"

    @classmethod
    def setUpClass(cls):
        cls.plantilla = Path(cls.enterClassContext(tempfile.TemporaryDirectory())).resolve()
        ruta = cls.plantilla / f"docs/plan/tasks/{cls.iid}.md"
        ruta.parent.mkdir(parents=True)
        ruta.write_text(
            f"---\nid: {cls.iid}\nversion: v1.3.11\nstatus: planned\ntitle: Entrega segura\n---\n", encoding="utf-8"
        )
        (cls.plantilla / "task_config.yaml").write_text("project:\n  version: v1.3.11\n", encoding="utf-8")
        for args in (
            ("init", "-qb", cls.rama),
            ("config", "user.name", "Pruebas"),
            ("config", "user.email", "test@example.invalid"),
            ("config", "commit.gpgsign", "false"),
            ("add", "."),
            ("commit", "-qm", "base"),
        ):
            subprocess.check_call(["git", *args], cwd=cls.plantilla)
        motor.excluir(cls.plantilla)
        cls.inicial = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=cls.plantilla, encoding="utf-8").strip()

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        shutil.copytree(self.plantilla, self.root, dirs_exist_ok=True)
        self.ficha = self.root / f"docs/plan/tasks/{self.iid}.md"

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, encoding="utf-8").strip()

    def ejecutar(self, editar):
        with patch.object(motor, "_invocar_con_reservas", side_effect=editar), patch.object(motor, "avisar"):
            return motor.bucle(self.root, max_pasos=1, espera_max=0, reintentos_arnes=0)

    def terminar(self, *args, **kwargs):
        motor.intervencion._actualizar_estado_ficha(self.ficha, "completed")
        (self.root / "archivo [1].txt").write_text("listo\n", encoding="utf-8")
        return 0, {}, "Listo"

    def test_solo_el_motor_confirma_y_verifica_el_commit(self):
        def editar(root, rol, paso, iid, prompt, **kwargs):
            self.assertEqual((rol, paso, iid), ("artemisa", "task-dev", self.iid))
            self.assertIn("sin preparar", prompt)
            self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
            return self.terminar()

        self.assertEqual(self.ejecutar(editar), 0)
        self.assertEqual(self.git("rev-parse", "HEAD^"), self.inicial)
        self.assertIn(self.iid, self.git("log", "-1", "--format=%s"))
        self.assertEqual(self.git("show", "HEAD:archivo [1].txt"), "listo")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(motor.leer_metricas(self.root)[-1]["commit"], self.git("rev-parse", "HEAD"))
        informe = self.root / f"docs/review/code_reviews/{self.iid}-code-review.md"
        self.assertIn("N/A", informe.read_text(encoding="utf-8"))
        self.assertEqual(motor.estado(self.root)[1], "revisar-version")
        self.assertEqual(revisiones.pendientes_cierre(self.root, "v1.3.11"), [])

    def comprobar_revision_pendiente(self):
        self.assertEqual(motor.estado(self.root)[1:3], ("revisar-tarea", self.iid))
        (pendiente,) = revisiones.pendientes_cierre(self.root, "v1.3.11")
        self.assertIn(self.iid, pendiente)
        self.assertIn("revisar-tarea", pendiente)

    def test_aprobacion_de_avance_se_conserva_sin_aprobar_la_entrega_posterior(self):
        motor.intervencion._actualizar_estado_ficha(self.ficha, "in_progress")
        huella_avance = motor.huella_producto(self.root)

        def implementar(*args, **kwargs):
            (self.root / "orchestration.json").write_text("{}\n", encoding="utf-8")
            return self.terminar()

        with (
            patch.dict(os.environ, ORQUESTAR_ID="", ORQUESTAR_PASO="manual"),
            patch.object(motor, "_invocar_con_reservas", return_value=(0, {}, "**Veredicto:** APROBADO")) as invocar,
        ):
            self.assertEqual(motor.agente(self.root, "hades", self.iid), 0)
            invocar.side_effect = implementar
            self.assertEqual(motor.agente(self.root, "artemisa", self.iid), 0)

        self.comprobar_revision_pendiente()
        (avance,) = (self.root / "docs/review/code_reviews/historial").glob("*-avance-*.md")
        texto = avance.read_text(encoding="utf-8")
        for dato in ("APROBADO", f"Ficha: {self.iid}", "Fecha:", f"Producto revisado: {huella_avance}"):
            self.assertIn(dato, texto)

    def test_retomar_con_un_manual_no_exime_el_trabajo_previo(self):
        motor.intervencion._actualizar_estado_ficha(self.ficha, "in_progress")
        (self.root / "adevv").mkdir()
        (self.root / "adevv/revisiones.py").write_text("parcial = True\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "avance")
        self.assertEqual(self.ejecutar(self.terminar), 0)
        self.comprobar_revision_pendiente()

    def test_la_entrega_no_puede_eximirse_cambiando_las_rutas_criticas(self):
        def editar(root, *args, **kwargs):
            (root / "adevv").mkdir()
            (root / "adevv/revisiones.py").write_text("cambio = True\n", encoding="utf-8")
            (root / "orchestration.json").write_text('{"execution": {"critical_paths": ["src/"]}}', encoding="utf-8")
            return self.terminar()

        self.assertEqual(self.ejecutar(editar), 0)
        self.comprobar_revision_pendiente()

    def test_entrega_en_ruta_critica_con_punto_no_se_exime(self):
        ruta = ".github/workflows/release.yml"
        (self.root / "orchestration.json").write_text(
            '{"execution": {"critical_paths": [".github/workflows/"]}}', encoding="utf-8"
        )
        self.git("add", ".")
        self.git("commit", "-qm", "configurar ruta critica")

        def editar(root, *args, **kwargs):
            motor.intervencion._actualizar_estado_ficha(self.ficha, "completed")
            flujo = root / ruta
            flujo.parent.mkdir(parents=True)
            flujo.write_text("name: Release\n", encoding="utf-8")
            return 0, {}, "Listo"

        self.assertEqual(self.ejecutar(editar), 0)
        self.comprobar_revision_pendiente()
        self.assertFalse((self.root / f"docs/review/code_reviews/{self.iid}-code-review.md").exists())
        self.assertEqual(motor.contexto_ejecucion.toca_superficie_critica(self.root, ["./" + ruta]), [ruta])

    def test_inventario_es_critico_por_defecto_y_respeta_la_configuracion(self):
        rutas = ["adevv/inventario.py", "adevv/revisiones.py", "src/app.py"]
        self.assertEqual(motor.contexto_ejecucion.toca_superficie_critica(self.root, rutas), rutas[:2])
        (self.root / "orchestration.json").write_text('{"execution": {"critical_paths": ["src/"]}}', encoding="utf-8")
        self.assertEqual(motor.contexto_ejecucion.toca_superficie_critica(self.root, rutas), ["src/app.py"])

    def test_entrega_individual_separa_implementacion_y_dictamen_sin_rastrear_historial(self):
        informe = self.root / f"docs/review/code_reviews/{self.iid}-code-review.md"
        salida = io.StringIO()

        def implementar(*args, **kwargs):
            motor.intervencion._actualizar_estado_ficha(self.ficha, "completed")
            (self.root / "orchestration.json").write_text("{}\n", encoding="utf-8")
            return 0, {}, "**Veredicto:** APROBADO"

        with (
            patch.dict(os.environ, ORQUESTAR_ID="", ORQUESTAR_PASO="manual"),
            patch.object(motor, "_invocar_con_reservas", side_effect=implementar) as invocar,
            patch("sys.stdout", salida),
        ):
            self.assertEqual(motor.agente(self.root, "artemisa", f"Resuelve {self.iid}"), 0)
            self.assertIn("revisión pendiente", salida.getvalue())
            self.assertNotIn("veredicto", motor.leer_metricas(self.root)[-1])
            self.assertFalse(informe.exists())
            self.assertEqual(motor.estado(self.root)[1:3], ("revisar-tarea", self.iid))
            self.assertIn("informe ausente", motor.altas_backlog.avisos_version(self.root, "v1.3.11")[0])

            def autoaprobar(*args, **kwargs):
                informe.parent.mkdir(parents=True, exist_ok=True)
                informe.write_text("**Veredicto:** APROBADO\n", encoding="utf-8")
                return 0, {}, "Listo"

            invocar.side_effect = autoaprobar
            self.assertEqual(motor.agente(self.root, "artemisa", self.iid), 1)
            self.assertFalse(informe.exists())
            (pendiente,) = informe.parent.glob("*.pendiente")
            self.assertIn(b"APROBADO", pendiente.read_bytes())
            self.assertEqual(motor.estado(self.root)[1], "revisar-tarea")
            invocar.side_effect = None
            invocar.return_value = (0, {}, "**Veredicto:** RECHAZADO\nFalta una prueba.")
            self.assertEqual(motor.agente(self.root, "hades", self.iid), 0)
            self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", self.iid))
            rechazo = informe.read_bytes()
            invocar.side_effect = implementar
            self.assertEqual(motor.agente(self.root, "artemisa", self.iid), 0)
            self.assertEqual(motor.estado(self.root)[1], "revisar-tarea")
            invocar.side_effect = None
            invocar.return_value = (0, {}, "**Veredicto:** APROBADO\nPruebas verificadas.")
            self.assertEqual(motor.agente(self.root, "hades", f"Revisa {self.iid}"), 0)
        (historico,) = (informe.parent / "historial").glob("*.md")
        self.assertEqual(historico.read_bytes(), rechazo)
        aprobado = informe.read_bytes()
        self.assertIn(f"Ficha: {self.iid}".encode(), aprobado)
        with (
            patch.dict(os.environ, ORQUESTAR_ID="", ORQUESTAR_PASO="manual"),
            patch.object(motor, "_invocar_con_reservas", side_effect=implementar) as segunda,
            patch("sys.stderr", new_callable=io.StringIO) as error,
        ):
            self.assertEqual(motor.agente(self.root, "artemisa", self.iid), 1)
            segunda.assert_not_called()
            self.assertIn(self.iid, error.getvalue())
            self.assertIn("nueva ficha", error.getvalue())
        motor.intervencion._actualizar_estado_ficha(self.ficha, "completed", nota="Ajuste administrativo")
        (self.root / "otro.txt").write_text("otra entrega\n", encoding="utf-8")
        self.assertEqual(motor.estado(self.root)[1], "revisar-version")
        self.assertEqual(informe.read_bytes(), aprobado)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_cambios_previos_no_se_incluyen_ni_se_lanza_el_agente(self):
        (self.root / "mio").write_text("usuario", encoding="utf-8")
        for preparado in (False, True):
            if preparado:
                self.git("add", "mio")
            antes = self.git("status", "--porcelain")
            self.assertEqual(self.ejecutar(AssertionError("no lanzar")), 1)
            self.assertEqual(self.git("status", "--porcelain"), antes)
            self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)

    def test_commit_usa_el_contenido_validado_si_hay_una_edicion_tardia(self):
        ejecutar_git = entrega._git

        def simular_edicion(root, operacion, *args, **kwargs):
            if operacion == "commit":
                (root / "archivo [1].txt").write_text("edición posterior", encoding="utf-8")
            return ejecutar_git(root, operacion, *args, **kwargs)

        with patch.object(entrega, "_git", side_effect=simular_edicion):
            self.assertEqual(self.ejecutar(self.terminar), 1)
        self.assertEqual(self.git("show", "HEAD:archivo [1].txt"), "listo")
        self.assertEqual((self.root / "archivo [1].txt").read_text(encoding="utf-8"), "edición posterior")

    def test_timeout_con_ediciones_no_confirma_ni_deja_cerrada_la_ficha(self):
        def editar(*args, **kwargs):
            self.terminar()
            return 124, {}, "interrumpido"

        self.assertEqual(self.ejecutar(editar), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertTrue((self.root / "archivo [1].txt").exists())
        self.assertEqual(motor.frontmatter(self.ficha)["status"], "in_progress")

    def test_pregunta_humana_confirma_la_entrega_bloqueada_y_permite_reanudar(self):
        def preguntar(root, rol, paso, iid, prompt, **kwargs):
            (root / "avance.py").write_text("PARCIAL = True\n", encoding="utf-8")
            motor.intervencion.solicitar(root, motor, iid, "¿Confirmas la decisión?", self.rama)
            return 1, {"intervencion": "pregunta registrada"}, "Pregunta registrada"

        with (
            patch.object(motor, "_invocar_con_reservas", side_effect=preguntar),
            patch.object(motor, "avisar") as aviso,
        ):
            self.assertEqual(motor.bucle(self.root, espera_max=0), 1)
        aviso.assert_called_once_with(self.root, "bloqueo", "Q-0001: ¿Confirmas la decisión?")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("PARCIAL", self.git("show", "HEAD:avance.py"))
        self.assertEqual(motor.frontmatter(self.ficha)["status"], "blocked")
        motor.responder_pregunta(self.root, "123", "Q-0001 Sí")
        self.assertEqual(self.ejecutar(self.terminar), 0)

    def preguntar(self, objetivo):
        with patch.dict(os.environ, ORQUESTAR_PASO=""):
            return motor.main(["--root", str(self.root), "--preguntar", objetivo, "¿Continuar?"])

    def test_preguntar_por_ficha_ajena_no_cambia_registro_ficha_ni_git(self):
        self.ficha.write_text(self.ficha.read_text(encoding="utf-8").replace("v1.3.11", "v1.4"), encoding="utf-8")
        anterior = self.ficha.read_bytes()
        with patch("sys.stderr", new_callable=io.StringIO) as error:
            self.assertNotEqual(self.preguntar(self.iid), 0)
        self.assertIn("no pertenece", error.getvalue())
        self.assertFalse((self.root / motor.intervencion.ARCHIVO).exists())
        self.assertEqual(self.ficha.read_bytes(), anterior)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_pregunta_no_reabre_una_entrega_aprobada(self):
        motor.intervencion._actualizar_estado_ficha(self.ficha, "completed")
        informe = self.root / f"docs/review/code_reviews/{self.iid}-code-review.md"
        informe.parent.mkdir(parents=True)
        informe.write_text(f"**Veredicto:** APROBADO\nFicha: {self.iid}\n", encoding="utf-8")
        motor.intervencion._actualizar_estado_ficha(self.ficha, "completed", nota="Anotación administrativa")
        antes = self.ficha.read_bytes(), informe.read_bytes()
        with patch("sys.stderr", new_callable=io.StringIO) as error:
            self.assertNotEqual(self.preguntar(self.iid), 0)
        self.assertIn("cerrada", error.getvalue())
        self.assertFalse((self.root / motor.intervencion.ARCHIVO).exists())
        self.assertEqual((self.ficha.read_bytes(), informe.read_bytes()), antes)
        self.assertEqual(motor.estado(self.root)[1], "revisar-version")
        self.assertEqual(revisiones.pendientes_cierre(self.root, "v1.3.11"), [])
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)

    def test_respuesta_pendiente_no_reabre_una_ficha_cerrada_despues(self):
        qid = motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?")
        motor.intervencion._actualizar_estado_ficha(self.ficha, "completed")
        antes = self.ficha.read_bytes()
        with patch("sys.stdout", new_callable=io.StringIO) as salida:
            self.assertNotEqual(motor.main(["--root", str(self.root), "--responder", qid, "Sí"]), 0)
        self.assertIn("cerrada", salida.getvalue())
        self.assertEqual(self.ficha.read_bytes(), antes)
        self.assertEqual(motor.intervencion.pendiente_para(self.root, self.iid)["id"], qid)

    def test_pregunta_y_respuesta_conservan_el_archivo_original(self):
        original = self.ficha.stat()
        qid = motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?")
        self.assertTrue(os.path.samestat(original, self.ficha.stat()), "Preguntar sustituyó la ficha")
        ok, mensaje = motor.intervencion.responder(self.root, motor, qid, "Sí")
        self.assertTrue(ok, mensaje)
        self.assertTrue(os.path.samestat(original, self.ficha.stat()), "Responder sustituyó la ficha")

    def test_pregunta_restaura_la_misma_ficha_si_falla_el_registro(self):
        original = self.ficha.stat()
        antes = self.ficha.read_bytes()
        with patch.object(motor.intervencion, "_guardar", side_effect=OSError("registro no disponible")):
            with self.assertRaisesRegex(OSError, "registro no disponible"):
                motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?")
        self.assertTrue(os.path.samestat(original, self.ficha.stat()))
        self.assertEqual(self.ficha.read_bytes(), antes)
        self.assertIsNone(motor.intervencion.pendiente_para(self.root, self.iid))
        motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?")
        self.assertEqual(self.ficha.read_text(encoding="utf-8").count("Pregunta pendiente"), 1)

    def test_respuesta_con_bom_reactiva_la_ficha_en_el_selector(self):
        qid = motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?")
        self.ficha.write_bytes(b"\xef\xbb\xbf" + self.ficha.read_bytes())
        self.assertEqual(motor.estado(self.root)[0], "PARAR")
        ok, mensaje = motor.intervencion.responder(self.root, motor, qid, "Sí")
        self.assertTrue(ok, mensaje)
        self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", self.iid))
        self.assertNotIn("pendiente_de", motor.frontmatter(self.ficha))
        self.assertTrue(self.ficha.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertIsNone(motor.intervencion.pendiente_para(self.root, self.iid))
        motor.intervencion.solicitar(self.root, motor, self.iid, "¿Algo más?")
        self.assertEqual(motor.estado(self.root)[0], "PARAR")

    def test_respuesta_se_puede_reintentar_si_falla_la_actualizacion(self):
        qid = motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?")
        preguntas = self.root / motor.intervencion.ARCHIVO
        antes = preguntas.read_bytes(), self.ficha.read_bytes()

        def escritura_parcial(ficha, *args, **kwargs):
            ficha.write_bytes(b"---\n")
            raise OSError("sin espacio")

        for operacion, fallo in (
            ("_actualizar_estado_ficha", escritura_parcial),
            ("_actualizar_estado_ficha", None),
            ("load_yaml", None),
            ("_guardar", OSError("registro no disponible")),
            ("_guardar", ValueError("registro inválido")),
        ):
            with (
                self.subTest(operacion=operacion, fallo=fallo),
                patch.object(motor.intervencion, operacion, side_effect=fallo, return_value=None),
            ):
                ok, mensaje = motor.intervencion.responder(self.root, motor, qid, "Sí")
                self.assertFalse(ok, mensaje)
                self.assertIn("sigue pendiente", mensaje)
                self.assertEqual((preguntas.read_bytes(), self.ficha.read_bytes()), antes)
                self.assertEqual(motor.estado(self.root)[0], "PARAR")
        ok, mensaje = motor.intervencion.responder(self.root, motor, qid, "Sí")
        self.assertTrue(ok, mensaje)
        self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", self.iid))
        self.assertEqual(self.ficha.read_text(encoding="utf-8").count("Respuesta humana"), 1)

    def test_preguntar_solo_confirma_la_ficha_y_admite_versiones(self):
        (self.root / "ajeno.txt").write_text("preparado", encoding="utf-8")
        self.git("add", "ajeno.txt")
        self.assertEqual(self.preguntar("v1.3.11"), 0)
        self.assertIsNotNone(motor.intervencion.pendiente_para(self.root, "v1.3.11"))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(self.preguntar(self.iid), 0)
        self.assertEqual(motor.frontmatter(self.ficha)["status"], "blocked")
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD"), self.ficha.relative_to(self.root).as_posix())
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "ajeno.txt")
        self.assertEqual(self.git("show", ":ajeno.txt"), "preparado")

    def test_respuesta_por_pregunta_o_ficha_ajena_conserva_el_bloqueo(self):
        qid = motor.intervencion.solicitar(self.root, motor, self.iid, "¿Continuar?", self.rama)
        self.ficha.write_text(self.ficha.read_text(encoding="utf-8").replace("v1.3.11", "v1.4"), encoding="utf-8")
        preguntas = self.root / motor.intervencion.ARCHIVO
        antes = preguntas.read_bytes(), self.ficha.read_bytes()
        for referencia in (qid, self.iid):
            with self.subTest(referencia=referencia):
                mensaje = motor.responder_pregunta(self.root, "cli", f"{referencia} Sí")
                self.assertIn("no pertenece", mensaje)
                self.assertEqual((preguntas.read_bytes(), self.ficha.read_bytes()), antes)
                self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
                self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_recupera_dentro_de_la_entrega_con_sesion_perfil_y_ediciones(self):
        perfil = {
            "harness": "codex",
            "model": "astra",
            "effort": "max",
            "estricto": True,
            "reserva": [{"harness": "agy"}],
        }
        (self.root / "orchestration.json").write_text(json.dumps({"artemisa": perfil}), encoding="utf-8")
        self.git("add", "orchestration.json")
        self.git("commit", "-qm", "perfil")
        parcial = self.root / "avance.py"

        def simular(cmd, root, arnes, **kw):
            self.assertEqual(arnes, "codex")
            self.assertIn("astra", cmd)
            self.assertIn('model_reasoning_effort="max"', cmd)
            self.assertIn('approval_policy="never"', cmd)
            self.assertIsNone(kw["timeout"])
            self.assertIn(self.iid, kw["entrada"])
            if not parcial.exists():
                parcial.write_text("x = 1", encoding="utf-8")
                return 124, {"sesion": "hilo-1", "inactividad": True}, ""
            self.assertIn("resume", cmd)
            self.assertIn("hilo-1", cmd)
            self.assertIn('sandbox_mode="workspace-write"', cmd)
            self.assertEqual(parcial.read_text(encoding="utf-8"), "x = 1")
            return self.terminar()

        with (
            patch.object(motor, "buscar_ejecutable", return_value="codex"),
            patch.object(motor, "lanzar", side_effect=simular) as lanzar,
            patch.object(motor, "_dormir_con_espera", side_effect=AssertionError("espera técnica")),
            patch.object(motor, "avisar"),
        ):
            self.assertEqual(motor.bucle(self.root, max_pasos=1, espera_max=0), 0)
        self.assertEqual(lanzar.call_count, 2)
        self.assertEqual(self.git("show", "HEAD:avance.py"), "x = 1")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("reintentar", [r.get("decision") for r in motor.leer_metricas(self.root)])

    def test_no_reanuda_si_la_ficha_ya_no_pertenece_a_la_version(self):
        def cambiar_version(*args, **kwargs):
            texto = self.ficha.read_text(encoding="utf-8")
            self.ficha.write_text(texto.replace("v1.3.11", "v1.4"), encoding="utf-8")
            return 124, {"sesion": "hilo-1"}, "timeout"

        with (
            patch.object(motor, "_invocar_con_reservas", side_effect=cambiar_version) as invocar,
            patch.object(motor, "avisar"),
        ):
            self.assertEqual(motor.bucle(self.root, max_pasos=1, reintentos_arnes=1), 1)
        invocar.assert_called_once()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(motor.frontmatter(self.ficha)["version"], "v1.4")

    def test_no_reintenta_resolver_version_si_cambia_el_manifiesto(self):
        cfg = self.root / "task_config.yaml"
        ref = entrega.iniciar(self.root, self.rama)

        def cambiar_version(*args, **kwargs):
            cfg.write_text("project:\n  version: v1.4.0\n", encoding="utf-8")
            return 124, {"sesion": "hilo-1"}, "timeout"

        with (
            patch.object(motor, "_invocar_con_reservas", side_effect=cambiar_version) as invocar,
            patch.object(motor, "avisar"),
            self.assertRaisesRegex(entrega.EntregaError, "versión activa v1.4"),
        ):
            motor._invocar_supervisado(self.root, "artemisa", "resolver-version", "v1.3.11", "resuelve", 1, ref=ref)
        invocar.assert_called_once()
        self.assertIn("v1.4.0", cfg.read_text(encoding="utf-8"))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)

    def test_no_confirma_en_otra_rama(self):
        def editar(*args, **kwargs):
            self.git("switch", "-qc", "otra")
            return self.terminar()

        self.assertEqual(self.ejecutar(editar), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(self.git("branch", "--show-current"), "otra")

    def test_deniega_secretos_y_cambios_ajenos_a_la_ficha(self):
        ref = entrega.iniciar(self.root, self.rama)
        for ruta in (self.root / ".env.local", self.ficha.with_name("otra.md"), self.root / "secreto.pem"):
            ruta.write_text("dato de prueba", encoding="utf-8")
            with self.assertRaises(entrega.EntregaError):
                entrega.confirmar(self.root, ref, "prueba", ficha=self.ficha, carpetas=(self.ficha.parent,))
            self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
            ruta.unlink()
        with self.assertRaises(entrega.EntregaError):
            entrega.comprobar_ruta(self.root, self.root / ".." / "externo")

    def test_fallo_git_conserva_ediciones_y_no_declara_exito(self):
        self.git("config", "user.name", "")
        self.assertEqual(self.ejecutar(self.terminar), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(motor.frontmatter(self.ficha)["status"], "in_progress")
        self.assertTrue((self.root / "archivo [1].txt").exists())
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_revision_no_confirmada_no_libera_el_cierre_al_reiniciar(self):
        self.terminar()
        informe = self.root / f"docs/review/code_reviews/{self.iid}-code-review.md"
        informe.parent.mkdir(parents=True)
        informe.write_text("**Veredicto:** APROBADO\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "terminar ficha")
        self.git("config", "user.name", "")
        self.assertEqual(self.ejecutar(lambda *args, **kw: (0, {}, "**Veredicto:** APROBADO")), 1)
        carpeta = self.root / "docs/review/versions"
        self.assertFalse((carpeta / "v1.3.11-arquitectura.md").exists())
        self.assertEqual(len(list(carpeta.glob("*.pendiente"))), 1)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertEqual(self.ejecutar(AssertionError("no relanzar con ediciones pendientes")), 1)

    def test_revision_ignorada_por_git_no_libera_el_cierre(self):
        (self.root / ".gitignore").write_text("docs/review/versions/\n", encoding="utf-8")
        self.git("add", ".gitignore")
        self.git("commit", "-qm", "ignorar informes")
        referencia = self.git("rev-parse", "HEAD")
        with patch.object(motor, "_invocar_con_reservas", return_value=(0, {}, "**Veredicto:** APROBADO")):
            with self.assertRaisesRegex(entrega.EntregaError, "ignorada"):
                motor._ejecutar_revision_directa(self.root, "revisar-version", "v1.3.11", self.rama)
        self.assertEqual(self.git("rev-parse", "HEAD"), referencia)
        self.assertFalse((self.root / "docs/review/versions/v1.3.11-arquitectura.md").exists())

    def test_apertura_espera_decision_explicita_y_respeta_denegacion(self):
        self.git("branch", "-m", "main")
        with (
            patch.dict(os.environ, ORQUESTAR_PASO=""),
            patch.object(motor, "_invocar_con_reservas") as invocar,
            patch.object(motor, "avisar") as aviso,
        ):
            self.assertEqual(motor.bucle(self.root, espera_max=0), 1)
            self.assertIn("Q-0001", motor.parte(self.root))
            self.assertIn("pendiente", motor.responder_pregunta(self.root, "cli", "Q-0001 tal vez"))
            self.assertEqual(motor.bucle(self.root, espera_max=0), 1)
            self.assertIn("denegada", motor.responder_pregunta(self.root, "123", "Q-0001 no"))
            self.assertIn("denegada", motor.responder_pregunta(self.root, "cli", "Q-0001 sí"))
            self.assertEqual(motor.bucle(self.root, espera_max=0), 1)
        invocar.assert_not_called()
        aviso.assert_called_once()
        self.assertIn("abrir", aviso.call_args.args[2])
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_apertura_con_version_alineada_no_necesita_ediciones(self):
        self.git("branch", "-m", "main")
        self.assertEqual(
            motor.main(["--root", str(self.root), "--aprobacion", "v1.3.11", "abrir", "--decision", "sí"]), 0
        )
        with (
            patch.object(
                motor, "_invocar_con_reservas", side_effect=[(124, {}, "timeout"), (0, {}, "Manifiestos alineados")]
            ) as invocar,
            patch.object(motor, "avisar"),
        ):
            self.assertEqual(motor.bucle(self.root, max_pasos=1, espera_max=0, reintentos_arnes=1), 0)
        self.assertEqual(invocar.call_count, 2)
        self.assertEqual(self.git("branch", "--show-current"), self.rama)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)

    def test_inicializacion_con_indice_del_usuario_no_absorbe_sus_archivos(self):
        (self.root / "task_config.yaml").unlink()
        requisitos = self.root / "docs/requirements/requirements.md"
        requisitos.parent.mkdir(parents=True)
        requisitos.write_text("Requisitos", encoding="utf-8")
        self.git("add", ".")
        indice = self.git("write-tree")
        with self.assertRaisesRegex(SystemExit, "cambios previos"):
            motor.validar_lanzamiento_bucle(self.root)
        self.assertEqual(self.git("write-tree"), indice)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)

    def test_requisitos_iniciales_y_crlf_sin_configuracion_personal(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"),
        ):
            root = Path(tmp).resolve()
            requisitos = root / "docs/requirements/requirements.md"
            requisitos.parent.mkdir(parents=True)
            requisitos.write_bytes(b"Inicio\r\n")
            motor.validar_lanzamiento_bucle(root)
            self.root = root
            self.git("config", "user.name", "Test")
            self.git("config", "user.email", "test@example.invalid")

            def editar(*args, **kwargs):
                requisitos.with_name("req_analysis.md").write_bytes(b"Analisis\r\n")
                return 0, {}, "ok"

            self.assertEqual(self.ejecutar(editar), 0)
            self.assertEqual(self.git("status", "--porcelain"), "")
            self.assertEqual(self.git("show", "HEAD:docs/requirements/req_analysis.md"), "Analisis")

    def test_validacion_roja_impide_el_commit(self):
        def editar(*args, **kwargs):
            (self.root / "error.py").write_text("def roto(\n", encoding="utf-8")
            return self.terminar()

        with patch.object(entrega.shutil, "which", return_value="ruff"):
            self.assertEqual(self.ejecutar(editar), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.inicial)
        self.assertEqual(motor.frontmatter(self.ficha)["status"], "in_progress")
        self.assertTrue((self.root / "error.py").exists())


class PermisosTests(unittest.TestCase):
    def test_sandbox_nativo_de_codex_solo_en_windows(self):
        for sistema in ("nt", "posix"):
            for sesion in (None, "sesion"):
                with self.subTest(sistema=sistema, sesion=sesion), patch.object(os, "name", sistema):
                    cmd = motor.base_comando_agente("codex", "revisa", sesion)
                    self.assertIn("--ignore-user-config", cmd)
                    self.assertIn("--ignore-rules", cmd)
                    self.assertEqual(cmd[-1], "-")
                    opciones = [arg for arg in cmd if arg.startswith("windows.sandbox=")]
                    self.assertEqual(opciones, ['windows.sandbox="elevated"'] if sistema == "nt" else [])

    @unittest.skipUnless(os.name == "nt" and shutil.which("codex.exe"), "Requiere Codex CLI en Windows")
    def test_codex_windows_permisos_efectivos_al_iniciar_y_reanudar(self):
        # La CLI registra el contexto antes de intentar contactar al proveedor ficticio.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            root = home / "proyecto"
            root.mkdir()
            env = dict(os.environ, CODEX_HOME=tmp)
            env.pop("CODEX_WINDOWS_REGISTERED_CORE", None)
            subprocess.run(["git", "init", "-q"], cwd=root, env=env, check=True)
            sesion = None
            for turno in (1, 2):
                cmd = motor.base_comando_agente("codex", "prueba", sesion)
                cmd[0] = shutil.which("codex.exe")
                cmd[-1:-1] = [
                    "-c",
                    "features.plugins=false",
                    "-c",
                    "features.apps=false",
                    "-c",
                    "analytics.enabled=false",
                    "-c",
                    'model_provider="simulado"',
                    "-c",
                    'model_providers.simulado={name="Local",base_url="sin-red://prueba/v1",wire_api="responses",'
                    "request_max_retries=0,stream_max_retries=0}",
                    "-m",
                    "prueba",
                ]
                resultado = subprocess.run(
                    cmd, cwd=root, env=env, input="prueba", capture_output=True, encoding="utf-8", timeout=20
                )
                eventos = [json.loads(linea) for linea in resultado.stdout.splitlines()]
                hilos = [e["thread_id"] for e in eventos if e["type"] == "thread.started"]
                self.assertEqual(len(hilos), 1, resultado.stderr)
                if sesion:
                    self.assertEqual(hilos[0], sesion)
                sesion = hilos[0]
                (registro,) = (home / "sessions").rglob("*.jsonl")
                entradas = map(json.loads, registro.read_text(encoding="utf-8").splitlines())
                contextos = [e["payload"] for e in entradas if e["type"] == "turn_context"]
                self.assertEqual(len(contextos), turno)
                contexto = contextos[-1]
                self.assertEqual(contexto["sandbox_policy"]["type"], "workspace-write")
                self.assertFalse(contexto["sandbox_policy"]["network_access"])
                self.assertEqual(contexto["approval_policy"], "never")

    def test_evento_final_fallido_no_se_convierte_en_exito_por_el_codigo_de_salida(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, "-c", """print('{"type":"turn.failed"}')"""]
            codigo, datos, _ = motor.lanzar(cmd, Path(tmp), "codex")
            self.assertNotEqual(codigo, 0)
            self.assertTrue(datos["error"])

    def test_plantillas_y_reanudacion_sin_permisos_generales(self):
        for sesion in (None, "sesion"):
            for arnes in ("codex", "claude", "agy"):
                cmd = motor.base_comando_agente(arnes, "revisa", sesion)
                self.assertFalse(any("dangerously" in arg or arg in ("--force", "--yolo") for arg in cmd))
                if arnes == "codex":
                    self.assertIn('approval_policy="never"', cmd)
                    self.assertIn('sandbox_mode="workspace-write"' if sesion else "workspace-write", cmd)
                    self.assertIn("sandbox_workspace_write.network_access=false", cmd)
                elif arnes == "claude":
                    self.assertIn("--restricted", cmd)
                    self.assertIn("dontAsk", cmd)
                    self.assertNotIn("Bash", cmd[cmd.index("--tools") + 1])
                else:
                    self.assertIn("--sandbox", cmd)
                    self.assertIn("unsandboxed(*)", json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"])

    def test_reserva_y_agente_manual_usan_el_mismo_aislamiento(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            perfil = {"harness": "cursor", "reserva": [{"harness": "codex", "model": "fijo"}]}
            (root / "orchestration.json").write_text(json.dumps({"artemisa": perfil}), encoding="utf-8")
            with (
                patch.dict(os.environ, ORQUESTAR_ID=""),
                patch.object(motor, "buscar_ejecutable", side_effect=lambda exe: exe),
                patch.object(motor, "lanzar", return_value=(0, {}, "ok")) as lanzar,
            ):
                self.assertEqual(motor.agente(root, "artemisa", "haz"), 0)
                lanzar.assert_called_once()
                self.assertIn("workspace-write", lanzar.call_args.args[0])
                perfil["estricto"] = True
                (root / "orchestration.json").write_text(json.dumps({"artemisa": perfil}), encoding="utf-8")
                self.assertNotEqual(motor.agente(root, "artemisa", "haz"), 0)
                lanzar.assert_called_once()
