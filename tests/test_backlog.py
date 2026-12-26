"""Altas y control de trabajo en repositorios Git aislados."""

import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from adevv import backlog, cli, release_tools
from tests.test_orquestar import motor


class AltaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plantilla = Path(cls.enterClassContext(tempfile.TemporaryDirectory())).resolve()
        ejemplo = cls()
        ejemplo.root = cls.plantilla
        ejemplo.crear_historial()

    def crear_historial(self):
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.name", "Pruebas")
        self.git("config", "user.email", "pruebas@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "core.hooksPath", ".git/hooks")
        self.escribir(self.root, "task_config.yaml", "project:\n  prefix: DEM\n  version: v1.3.0\n")
        self.escribir(self.root, "app.py", "uno\n")
        self.git("add", "--", "task_config.yaml", "app.py")
        self.git("commit", "-qm", "base")

    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.base / "repo"
        shutil.copytree(self.plantilla, self.root)
        self.borrador = self.escribir(
            self.base, "alta.md", '---\ntitle: "Ficha para más adelante"\nversion: v1.4.0\n---\n\n# {{ID}}\n'
        )

    def git(self, *args, root=None):
        return subprocess.check_output(
            ["git", "-C", str(root or self.root), *args], encoding="utf-8", stderr=subprocess.PIPE
        ).strip()

    def escribir(self, root, ruta, contenido):
        archivo = root / ruta
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(contenido, encoding="utf-8", newline="\n")
        return archivo

    def ejecutar_alta(self, tipo, *argumentos):
        salida, error = io.StringIO(), io.StringIO()
        with contextlib.chdir(self.root):
            codigo = cli.main_cli(["alta", tipo, "--ficha", str(self.borrador), *argumentos], out=salida, err=error)
        return codigo, salida.getvalue().strip(), error.getvalue().strip()

    def test_alta_con_adjuntos_en_rama_activa_y_cambios_ajenos_intactos(self):
        self.git("switch", "-qc", "release/v1.3")
        self.escribir(self.root, "app.py", "dos\n")
        self.git("add", "app.py")
        self.escribir(self.root, "app.py", "tres\n")
        (self.root / "captura.png").write_bytes(b"\x00\xff")
        codigo, salida, error = self.ejecutar_alta("bug", "--adjunto", str(self.root / "captura.png"))
        self.assertEqual((codigo, error), (0, ""))
        iid, rama, commit = salida.split(" · ")
        self.assertEqual((iid, rama, commit), ("B-DEM-0001", "release/v1.3", self.git("rev-parse", "HEAD")))
        ficha = "docs/plan/bugs/B-DEM-0001-ficha-para-mas-adelante.md"
        adjunto = "docs/plan/bugs/assets/B-DEM-0001/captura.png"
        self.assertEqual(
            set(self.git("diff-tree", "--no-commit-id", "-r", "--name-only", commit).splitlines()), {ficha, adjunto}
        )
        texto = self.git("show", f"HEAD:{ficha}")
        self.assertIn("version: v1.4.0", texto)
        self.assertIn("status: planned", texto)
        self.assertIn("assets/B-DEM-0001/captura.png", texto)
        self.assertEqual(
            subprocess.check_output(["git", "-C", str(self.root), "show", f"HEAD:{adjunto}"]),
            b"\x00\xff",
        )
        self.assertEqual(self.git("show", ":app.py"), "dos")
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), "tres\n")
        self.assertEqual((self.root / "captura.png").read_bytes(), b"\x00\xff")
        self.assertEqual(self.git("rev-parse", "main"), self.git("rev-parse", "HEAD^"))

    def test_fallos_reales_de_add_y_commit_conservan_arbol_e_indice(self):
        self.escribir(self.root, "app.py", "cambio preparado\n")
        self.git("add", "app.py")
        self.escribir(self.root, "app.py", "cambio local\n")
        exclude = self.root / ".git/info/exclude"
        self.escribir(self.root, ".git/info/exclude", "docs/plan/\n")
        cabeza = self.git("rev-parse", "HEAD")
        antes = self.git("status", "--porcelain")
        evidencia = self.escribir(self.base, "captura.txt", "evidencia\n")

        codigo, salida, error = self.ejecutar_alta("tarea", "--adjunto", str(evidencia))
        self.assertEqual((codigo, salida), (1, ""))
        self.assertIn("git add", error)
        self.assertIn("ignored", error)
        self.assertEqual(self.git("status", "--porcelain"), antes)
        self.assertEqual(self.git("rev-parse", "HEAD"), cabeza)

        exclude.write_text("", encoding="utf-8")
        self.git("config", "commit.gpgsign", "true")
        self.git("config", "gpg.format", "openpgp")
        self.git("config", "gpg.program", "adevv-firmante-inexistente")
        codigo, salida, error = self.ejecutar_alta("tarea", "--adjunto", str(evidencia))
        self.assertEqual((codigo, salida), (1, ""))
        self.assertIn("git commit", error)
        self.assertIn("adevv-firmante-inexistente", error)
        self.assertEqual(self.git("status", "--porcelain"), antes)
        self.assertEqual(self.git("rev-parse", "HEAD"), cabeza)
        self.assertFalse((self.root / "docs").exists())
        self.assertTrue(evidencia.exists())

        self.git("config", "commit.gpgsign", "false")
        codigo, salida, error = self.ejecutar_alta("tarea", "--adjunto", str(evidencia))
        self.assertEqual((codigo, error), (0, ""))
        self.assertTrue(salida.startswith("T-DEM-0001 · main · "))

    def preparar_version(self):
        self.git("switch", "-qc", "release/v1.3")
        ficha = self.escribir(
            self.root, "docs/plan/tasks/T-DEM-0007.md", "---\nid: T-DEM-0007\nversion: v1.3\nstatus: in_progress\n---\n"
        )
        self.git("add", ".")
        self.git("commit", "-qm", "versión activa")
        return ficha

    def comprobar(self, *args):
        salida = io.StringIO()
        with contextlib.chdir(self.root):
            codigo = cli.main_cli(["comprobar", *args], out=salida, err=salida)
        return codigo, salida.getvalue()

    def test_solo_la_copia_principal_aporta_fichas_y_recibe_altas(self):
        self.preparar_version()
        otro = self.base / "otra copia"
        self.git("worktree", "add", "-qb", "hotfix/v1.3.0", str(otro))
        self.escribir(otro, "docs/plan/tasks/T-DEM-0030.md", "---\nid: T-DEM-0030\nversion: v1.3\n---\n")
        self.assertIn("carpeta principal", motor.estado(otro)[1])
        with self.assertRaisesRegex(backlog.AltaError, "carpeta principal"), backlog.operacion(otro):
            self.fail("No debe registrar altas en la copia secundaria")
        self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", "T-DEM-0007"))
        codigo, salida, error = self.ejecutar_alta("tarea")
        self.assertEqual((codigo, error), (0, ""))
        self.assertTrue(salida.startswith("T-DEM-0008 · release/v1.3 · "))
        self.assertEqual(motor.estado(self.root)[1:3], ("task-dev", "T-DEM-0007"))
        self.assertEqual(self.comprobar("T-DEM-0007")[0], 0)
        self.assertIn("no pertenece", self.comprobar("T-DEM-0008")[1])
        futura = next((self.root / "docs/plan/tasks").glob("T-DEM-0008*.md"))
        futura.write_text(futura.read_text(encoding="utf-8").replace("planned", "in_progress"), encoding="utf-8")
        self.assertIn("T-DEM-0008", self.comprobar()[1])
        self.assertIn("No se encontró", self.comprobar("T-DEM-9999")[1])
        with (
            patch.dict(motor.os.environ, ORQUESTAR_ID="", ORQUESTAR_PASO="manual"),
            patch.object(motor, "get_active_version_dir", return_value=self.root),
            patch.object(motor, "_invocar_supervisado") as invocar,
        ):
            self.assertEqual(motor.agente(self.root, "artemisa", "Retoma T-DEM-0008"), 1)
            invocar.assert_not_called()
            invocar.return_value = (0, {}, "")
            self.assertEqual(motor.agente(self.root, "artemisa", "Retoma T-DEM-0007"), 0)
            self.assertEqual(invocar.call_args.args[3], "T-DEM-0007")

    def test_rama_y_parche_deben_coincidir_con_el_proyecto(self):
        ficha = self.preparar_version()
        self.git("switch", "-qc", "tarea/T-DEM-0007")
        self.assertIn("tarea/T-DEM-0007", motor.estado(self.root)[1])
        self.assertIn("tarea/T-DEM-0007", self.ejecutar_alta("bug")[2])
        with patch.object(release_tools, "validar_publicacion") as publicar:
            with self.assertRaisesRegex(release_tools.ReleaseValidationError, "tarea/T-DEM-0007"):
                release_tools.publicar_version(self.root, "v1.3.0")
            publicar.assert_not_called()
        self.assertEqual(self.comprobar()[0], 1)
        self.git("switch", "-q", "release/v1.3")
        self.escribir(self.root, "task_config.yaml", "project:\n  version: v1.3.1\n")
        self.assertIn("v1.3.1", motor.estado(self.root)[1])
        self.assertEqual(self.comprobar("T-DEM-0007")[0], 1)
        self.assertIn("in_progress", ficha.read_text(encoding="utf-8"))

    def test_cambiar_la_carpeta_o_ignorar_una_ficha_no_vacia_el_inventario(self):
        self.preparar_version()
        cfg = self.root / "task_config.yaml"
        anterior = cfg.read_text(encoding="utf-8")
        cfg.write_text(anterior + "levels:\n  master:\n    path: otro/\n", encoding="utf-8")
        self.assertIn("carpetas del inventario", motor.estado(self.root)[1])
        self.git("add", "task_config.yaml")
        self.assertIn("carpetas del inventario", motor.estado(self.root)[1])
        cfg.write_text(anterior, encoding="utf-8", newline="\n")
        self.escribir(self.root, ".git/info/exclude", "docs/plan/bugs/\n")
        self.escribir(self.root, "docs/plan/bugs/B-DEM-0001.md", "---\nid: B-DEM-0001\nversion: v1.3\n---\n")
        self.assertIn("Ficha oculta", motor.estado(self.root)[1])

    def test_volver_a_rutas_predeterminadas_no_oculta_una_tarea_aunque_queden_bugs(self):
        cfg = self.root / "task_config.yaml"
        base = cfg.read_text(encoding="utf-8")
        self.escribir(self.root, cfg, base + "levels:\n  master:\n    folders:\n      tasks: encargos/\n")
        self.escribir(
            self.root, "docs/plan/encargos/T-DEM-0007.md", "---\nid: T-DEM-0007\nversion: v1.3\nstatus: blocked\n---\n"
        )
        self.escribir(
            self.root, "docs/plan/bugs/B-DEM-0001.md", "---\nid: B-DEM-0001\nversion: v1.3\nstatus: cancelled\n---\n"
        )
        self.git("add", ".")
        self.git("commit", "-qm", "inventario personalizado")
        self.assertIn("T-DEM-0007", backlog.avisos_version(self.root, "v1.3")[0])
        self.escribir(self.root, cfg, base)
        self.assertIn("carpetas del inventario", "\n".join(backlog.avisos_version(self.root, "v1.3")))
        self.git("add", "task_config.yaml")
        self.assertIn("carpetas del inventario", motor.estado(self.root)[1])

    def test_inventario_parcial_bloquea_seleccion_alta_y_cierre(self):
        ficha = self.preparar_version()
        ruta = ficha.relative_to(self.root).as_posix()
        for marca in ("skip-worktree", "assume-unchanged"):
            self.git("update-index", "--" + marca, ruta)
            self.assertIn(ruta, motor.estado(self.root)[1])
            self.assertIn(ruta, self.comprobar()[1])
            self.git("update-index", "--no-" + marca, ruta)
        ficha.unlink()
        self.assertIn(ruta, motor.estado(self.root)[1])
        self.git("add", "-u")
        antes = self.git("write-tree")
        self.assertIn(ruta, motor.estado(self.root)[1])
        self.assertIn(ruta, backlog.avisos_version(self.root, "v1.3")[0])
        self.assertIn(ruta, self.ejecutar_alta("tarea")[2])
        self.assertEqual(self.git("write-tree"), antes)
        self.assertFalse(ficha.exists())

    def test_apertura_y_cierre_respetan_anteriores_y_futuras(self):
        ficha = self.preparar_version()
        anterior = self.escribir(
            self.root, "docs/plan/bugs/B-DEM-0001.md", "---\nid: B-DEM-0001\nversion: v1.2.9\nstatus: blocked\n---\n"
        )
        self.escribir(
            self.root, "docs/plan/tasks/T-DEM-0008.md", "---\nid: T-DEM-0008\nversion: v1.5\nstatus: planned\n---\n"
        )
        pendientes = "\n".join(backlog.avisos_version(self.root, "v1.3"))
        self.assertIn("B-DEM-0001", pendientes)
        self.assertIn("T-DEM-0007", pendientes)
        self.assertNotIn("T-DEM-0008", pendientes)
        self.assertIn("B-DEM-0001", motor.estado(self.root)[1])
        self.git("branch", "-M", "main")
        self.assertIn("B-DEM-0001", self.comprobar("--abrir", "v1.4")[1])
        for path, estado in ((anterior, "blocked"), (ficha, "in_progress")):
            path.write_text(path.read_text(encoding="utf-8").replace(estado, "cancelled"), encoding="utf-8")
        self.assertFalse(backlog.avisos_version(self.root, "v1.3"))
        self.assertIn("Cierra y etiqueta", release_tools.motivo_apertura(self.root, "main", "v1.4"))
        self.git("tag", "-a", "v1.3.0", "-m", "cerrada")
        self.assertEqual(self.comprobar("--abrir", "v1.4")[0], 0)


if __name__ == "__main__":
    unittest.main()
