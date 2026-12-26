"""Revisión previa, reapertura del cierre y publicación desde la carpeta principal."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from adevv import release_tools, revision_documental, revisiones
from tests.test_orquestar import motor


class IntercambioHadesTests(unittest.TestCase):
    def test_intercambio_aislado_hereda_permisos_en_windows_y_se_limpia_tras_error(self):
        padre = Path(self.enterContext(tempfile.TemporaryDirectory()))
        crear = os.mkdir
        modos = {}

        def registrar(ruta, mode=0o777, **kwargs):
            modos[Path(ruta)] = mode
            return crear(ruta, mode, **kwargs)

        with patch.object(os, "mkdir", side_effect=registrar), self.assertRaisesRegex(RuntimeError, "fallo del arnés"):
            with motor._directorio_revision(padre) as primera, motor._directorio_revision(padre) as segunda:
                self.assertNotEqual(primera, segunda)
                self.assertEqual(primera.parent, padre)
                self.assertEqual(modos[primera], 0o777 if os.name == "nt" else 0o700)
                (primera / "cambios.patch").write_text("parche", encoding="utf-8")
                (segunda / "documentacion.json").write_text("{}", encoding="utf-8")
                raise RuntimeError("fallo del arnés")
        self.assertEqual(list(padre.iterdir()), [])


class RevisionDocumentalTests(unittest.TestCase):
    rama = "release/v1.1"
    version = "v1.1.0"
    tutorial = "docs/tutorial.md"

    @classmethod
    def setUpClass(cls):
        cls.plantilla = Path(cls.enterClassContext(tempfile.TemporaryDirectory())).resolve()
        ejemplo = cls()
        ejemplo.root = cls.plantilla
        ejemplo.crear_historial()

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        shutil.copytree(self.plantilla, self.root, dirs_exist_ok=True)

    def crear_historial(self):
        self.git("init", "-qb", "main")
        self.git("config", "user.name", "Adevv pruebas")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.preparar("v1.0.0")
        self.escribir(self.tutorial, "Ejecuta comando-viejo.\n")
        self.escribir("comando.py", "NOMBRE = 'comando-viejo'\n")
        self.commit("versión previa")
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self.git("switch", "-qc", self.rama)
        self.preparar(self.version)
        self.escribir("comando.py", "NOMBRE = 'comando-nuevo'\n")
        self.escribir("CHANGELOG.md", "## [1.1.0]\n\nCambios.\n")
        self.escribir(
            "docs/plan/tasks/T-DEM-0001.md",
            f"---\nid: T-DEM-0001\nversion: {self.version}\nstatus: completed\n---\n",
        )
        self.escribir("docs/review/code_reviews/T-DEM-0001-code-review.md", "**Veredicto:** APROBADO\n")
        self.commit("cambia la opción pública")

    def preparar(self, version):
        self.escribir("task_config.yaml", f'project:\n  name: Demo\n  prefix: DEM\n  version: "{version}"\n')
        self.escribir("pyproject.toml", f'[project]\nname = "demo"\nversion = "{version[1:]}"\n')

    def escribir(self, ruta, texto):
        destino = self.root / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        return destino

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, encoding="utf-8").strip()

    def commit(self, mensaje):
        self.git("add", "--all")
        self.git("commit", "-qm", mensaje)

    def test_bucle_detecta_tutorial_fuera_del_diff_crea_tarea_y_vuelve_a_revisar(self):
        correccion = {
            "documento": self.tutorial,
            "motivo": "El comportamiento cambió de comando-viejo a comando-nuevo.",
            "resultado": "El tutorial indica cómo ejecutar comando-nuevo.",
        }
        revisiones = []

        def simular(root, rol, paso, iid, mandato, reintentos, **kw):
            if paso == "revisar-documentacion":
                informe, _ = kw["informes"][0]
                cambios = (informe.parent / "cambios.patch").read_text(encoding="utf-8")
                self.assertIn("comando-nuevo", cambios)
                self.assertIn(self.tutorial, mandato)
                if not revisiones:
                    self.assertNotIn(f"diff --git a/{self.tutorial}", cambios)
                revisiones.append(iid)
                pendiente = "comando-viejo" in (root / self.tutorial).read_text(encoding="utf-8")
                informe.write_text(
                    json.dumps(
                        {
                            "alcance": "Comprobé el comando documentado.",
                            "revisados": [self.tutorial],
                            "correcciones": [correccion] if pendiente else [],
                        }
                    ),
                    encoding="utf-8",
                )
            elif paso == "task-dev":
                self.assertEqual(iid, "T-DEM-0002")
                self.escribir(self.tutorial, "Ejecuta comando-nuevo.\n")
                motor.intervencion._actualizar_estado_ficha(motor.fichero_de(root, iid), "completed")
            else:
                self.fail(f"Paso inesperado: {paso}")
            return 0, {}, ""

        with patch.object(motor, "_invocar_supervisado", side_effect=simular), patch.object(motor, "avisar"):
            self.assertEqual(motor.bucle(self.root, max_pasos=1, espera_max=0), 0)
            self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", "T-DEM-0002"))
            with self.assertRaisesRegex(release_tools.ReleaseValidationError, "correcciones"):
                release_tools.validar_publicacion(self.root, self.version, origin_url=".")
            # Si se repite el registro tras una interrupción, el alta idempotente devuelve la misma ficha.
            revision = revision_documental.consultar(self.root, self.version)
            motor._registrar_correcciones_documentales(revision, [{**correccion, "motivo": "Se cambió el comando."}])
            self.assertEqual(motor.bucle(self.root, max_pasos=2, espera_max=0), 0)
        self.assertEqual(revisiones, ["v1.1", "v1.1"])
        self.assertEqual(motor.estado(self.root)[1], "revisar-version")
        self.assertEqual(len([i for i in motor.backlog(self.root) if i["id"] == "T-DEM-0002"]), 1)
        with self.assertRaisesRegex(release_tools.ReleaseValidationError, "arquitectura.*ausente"):
            release_tools.validar_publicacion(self.root, self.version, origin_url=".")
        self.escribir("docs/review/versions/v1.1-arquitectura.md", "**Veredicto:** APROBADO\n")
        self.assertEqual(release_tools.validar_publicacion(self.root, self.version, origin_url="."), (True, "OK"))

    def test_publicacion_bloquea_informe_incompleto_o_desactualizado(self):
        with self.assertRaisesRegex(release_tools.ReleaseValidationError, "Falta una revisión documental vigente"):
            release_tools.publicar_version(self.root, self.version, origin_url=".")
        revision = revision_documental.consultar(self.root, self.version)
        with self.assertRaises(ValueError):
            revision.sellar('{"revisados":[],"correcciones":[]}')
        with self.assertRaises(ValueError):
            revision.sellar('{"alcance":"x","revisados":[],"correcciones":[]}')
        informe = revision.sellar(
            '{"alcance":"El manual sigue vigente.","revisados":["docs/tutorial.md"],"correcciones":[]}'
        )
        self.escribir(revision.ruta.relative_to(self.root), json.dumps(informe))
        self.escribir("docs/review/versions/v1.1-arquitectura.md", "**Veredicto:** APROBADO\n")
        self.assertEqual(release_tools.validar_publicacion(self.root, self.version, origin_url="."), (True, "OK"))
        self.escribir("comando.py", "NOMBRE = 'comando-alternativo'\n")
        with self.assertRaisesRegex(release_tools.ReleaseValidationError, "Falta una revisión documental vigente"):
            release_tools.validar_publicacion(self.root, self.version, origin_url=".")
        self.git("rm", "--", self.tutorial)
        self.commit("retira la última guía")
        self.assertIn(self.tutorial, revision_documental.consultar(self.root, self.version).archivos)
        with self.assertRaisesRegex(release_tools.ReleaseValidationError, "Falta una revisión documental vigente"):
            release_tools.validar_publicacion(self.root, self.version, origin_url=".")

    def test_revision_posterior_reabre_la_misma_ficha_si_persiste_el_fallo(self):
        correccion = {
            "documento": self.tutorial,
            "motivo": "Cambió el comando.",
            "resultado": "Muestra el nuevo comando.",
        }
        revision = revision_documental.consultar(self.root, self.version)
        motor._registrar_correcciones_documentales(revision, [correccion])
        iid = "T-DEM-0002"
        ficha = motor.fichero_de(self.root, iid)
        informe = self.root / f"docs/review/code_reviews/{iid}-code-review.md"

        def entregar(ruta, contenido):
            def editar(*args, **kwargs):
                self.escribir(ruta, contenido)
                motor.intervencion._actualizar_estado_ficha(ficha, "completed")
                return 0, {}, ""

            with patch.object(motor, "_invocar_supervisado", side_effect=editar):
                motor._ejecutar_paso(self.root, "artemisa", "task-dev", iid, self.rama, "", "docs/requirements")

        entregar(self.tutorial, "Ejecuta comando-intermedio.\n")
        anterior = informe.read_bytes()
        self.assertIn(b"N/A", anterior)
        motor.intervencion._actualizar_estado_ficha(ficha, "completed", nota="Anotación administrativa")
        self.commit("anota la entrega")
        self.assertEqual(revisiones.pendientes_cierre(self.root, self.version), [])
        revision = revision_documental.consultar(self.root, self.version)
        with (
            patch.object(motor.entrega, "confirmar", side_effect=motor.entrega.EntregaError("fallo de confirmación")),
            self.assertRaisesRegex(motor.entrega.EntregaError, "fallo de confirmación"),
        ):
            motor._registrar_correcciones_documentales(revision, [correccion])
        self.assertEqual(informe.read_bytes(), anterior)
        self.assertEqual(motor.frontmatter(ficha)["status"], "completed")
        self.assertEqual(self.git("status", "--porcelain"), "")
        motor._registrar_correcciones_documentales(revision, [{**correccion, "motivo": "El ejemplo sigue desfasado."}])
        self.assertEqual(motor.frontmatter(ficha)["status"], "planned")
        self.assertIn("El ejemplo sigue desfasado.", ficha.read_text(encoding="utf-8"))
        self.assertIsNone(motor.fichero_de(self.root, "T-DEM-0003"))
        self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", iid))
        entregar("skills/orquestar/orquestar.py", "cambio = True\n")
        self.assertEqual(motor.estado(self.root)[1:3], ("revisar-tarea", iid))
        self.assertIn(iid, "".join(revisiones.pendientes_cierre(self.root, self.version)))
        self.assertFalse(informe.exists())
        (copia,) = (informe.parent / "historial").glob(f"{iid}-code-review-*.md")
        self.assertEqual(copia.read_bytes(), anterior)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_apertura_respeta_exenciones_implicitas_de_una_version_publicada(self):
        iid = "T-DEM-0001"
        self.git("rm", "-q", f"docs/review/code_reviews/{iid}-code-review.md")
        self.commit("entrega exenta con el motor anterior")
        self.assertEqual(motor.estado(self.root)[1:3], ("revisar-tarea", iid))
        self.assertIn(iid, "".join(revisiones.pendientes_cierre(self.root, self.version)))
        self.git("switch", "-q", "main")
        self.git("merge", "--ff-only", self.rama)
        self.git("tag", "-a", self.version, "-m", "publicada")
        self.escribir("docs/plan/tasks/T-DEM-0002.md", "---\nid: T-DEM-0002\nversion: v1.2\nstatus: planned\n---\n")
        self.assertEqual(motor.estado(self.root), ("PASO", "start-version", "v1.2"))
        motor.intervencion._actualizar_estado_ficha(motor.fichero_de(self.root, iid), "blocked")
        self.assertIn(iid, release_tools.motivo_apertura(self.root, "main", "v1.2"))

    def test_no_abre_siguiente_version_sin_cerrar_la_configurada(self):
        self.git("switch", "-q", "main")
        self.git("tag", "-d", "v1.0.0")
        self.escribir(
            "docs/plan/tasks/T-DEM-0009.md",
            "---\nid: T-DEM-0009\nversion: v1.1.0\nstatus: planned\n---\n",
        )
        self.commit("planifica v1.1")
        self.assertIn("Cierra y etiqueta v1.0.0", motor.estado(self.root)[1])
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0", "HEAD^")
        self.assertEqual(motor.estado(self.root), ("PASO", "start-version", "v1.1"))
        self.git("branch", "release/v1.0.5", self.rama)
        self.assertIn("Cierra e integra release/v1.0.5", motor.estado(self.root)[1])
        self.git("tag", "-a", "v1.0.5", "-m", "v1.0.5", "HEAD^")
        self.assertIn("Cierra e integra release/v1.0.5", motor.estado(self.root)[1])

    def test_fallo_de_preflight_restaura_la_rama_de_release_en_la_misma_carpeta(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        origen = Path(temporal.name)
        subprocess.run(["git", "init", "--bare", "-q", str(origen)], check=True)
        self.git("remote", "add", "origin", str(origen))
        self.git("push", "-q", "origin", "main")
        revision = revision_documental.consultar(self.root, self.version)
        informe = revision.sellar(
            '{"alcance":"Tutorial verificado.","revisados":["docs/tutorial.md"],"correcciones":[]}'
        )
        self.escribir(revision.ruta.relative_to(self.root), json.dumps(informe))
        self.escribir("docs/review/versions/v1.1-arquitectura.md", "**Veredicto:** APROBADO\n")
        self.commit("dictamen")
        rama, head = self.git("branch", "--show-current"), self.git("rev-parse", "HEAD")
        antes = self.git("worktree", "list", "--porcelain")
        cfg = {
            "project": {"version": self.version},
            "release": {"preflight": [f'"{sys.executable}" -c "raise SystemExit(7)"']},
        }
        with patch.object(release_tools, "_git", wraps=release_tools._git) as llamadas_git:
            with self.assertRaisesRegex(RuntimeError, "Fallo de preflight"):
                release_tools.publicar_version(self.root, self.version, str(origen), cfg=cfg)
            self.assertFalse(any(c.args[1] == "worktree" for c in llamadas_git.call_args_list))
        self.assertEqual((self.git("branch", "--show-current"), self.git("rev-parse", "HEAD")), (rama, head))
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("worktree", "list", "--porcelain"), antes)
        self.assertEqual(self.git("tag", "--list", self.version), "")
        cfg["release"]["preflight"] = [f'"{sys.executable}" -c "pass"']
        release_tools.publicar_version(self.root, self.version, str(origen), cfg=cfg)
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-list", "-n1", self.version), self.git("rev-parse", "main"))
