"""Altas completas en repositorios y worktrees de Git aislados."""

import contextlib
from concurrent.futures import ThreadPoolExecutor
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from adevv import backlog, cli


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
        self.escribir(self.root, "task_config.yaml", "project:\n  prefix: DEM\n")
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

    def test_altas_concurrentes_respetan_ids_de_historial_y_worktrees(self):
        otro = self.base / "otro worktree"
        self.git("worktree", "add", "-qb", "release/v1.3", str(otro))
        self.git("branch", "legado")
        self.git("switch", "-q", "legado", root=otro)
        anterior = "docs/plan/tasks/T-DEM-0020-borrada.md"
        self.escribir(otro, anterior, "Ficha que tuvo el ID 0020\n")
        self.git("add", anterior, root=otro)
        self.git("commit", "-qm", "ficha histórica", root=otro)
        self.git("rm", "-q", anterior, root=otro)
        self.git("commit", "-qm", "retirar ficha antigua", root=otro)
        self.git("switch", "-q", "release/v1.3", root=otro)
        codigo, salida, error = self.ejecutar_alta("tarea")
        self.assertEqual((codigo, error), (0, ""))
        self.assertTrue(salida.startswith("T-DEM-0021 · main · "))
        self.escribir(otro, "docs/plan/tasks/T-DEM-0030-local.md", "---\nid: T-DEM-0030\nversion: v1.4\n---\n")

        repo_adevv = Path(__file__).resolve().parents[1]
        env = {**os.environ, "PYTHONPATH": str(repo_adevv), "PYTHONIOENCODING": "utf-8"}
        cmd = [sys.executable, "-B", "-m", "adevv.cli", "alta", "tarea", "--ficha", str(self.borrador)]
        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            procesos = [
                ejecutor.submit(
                    subprocess.run, cmd, cwd=checkout, env=env, capture_output=True, encoding="utf-8", timeout=45
                )
                for checkout in (self.root, otro)
            ]
            resultados = [proceso.result() for proceso in procesos]
        self.assertEqual([r.returncode for r in resultados], [0, 0], [r.stderr for r in resultados])
        altas = [r.stdout.strip().split(" · ") for r in resultados]
        self.assertEqual({alta[0] for alta in altas}, {"T-DEM-0031", "T-DEM-0032"})
        for (iid, rama, commit), checkout in zip(altas, (self.root, otro)):
            self.assertEqual(
                (rama, commit),
                (self.git("branch", "--show-current", root=checkout), self.git("rev-parse", "HEAD", root=checkout)),
            )
            self.assertIn(iid, self.git("ls-tree", "-r", "--name-only", "HEAD", root=checkout))

        avisos = backlog.avisos_version(self.root, "v1.4.0")
        self.assertEqual(len(avisos), 2)
        self.assertTrue(any("T-DEM-0030" in a and "sin commit" in a for a in avisos))
        self.assertTrue(any(altas[1][0] in a and altas[1][2] in a for a in avisos))
        self.assertEqual(backlog.avisos_version(self.root, "v1.3"), [])
        self.git("merge", "-q", "--no-ff", "-m", "integrar", "release/v1.3")
        self.git("switch", "-qc", "release/v1.4")
        self.assertIn(altas[1][0], self.git("ls-tree", "-r", "--name-only", "HEAD"))
        self.assertEqual(len(backlog.avisos_version(self.root, "v1.4")), 1)


if __name__ == "__main__":
    unittest.main()
