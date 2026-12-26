"""B-ADV-0071. Ninguna prueba escribe en los perfiles reales."""

import io
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from adevv import cli, store, sync, updater
from tests import aislamiento_telegram  # noqa: F401


class ReglasGlobalesTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.destinos = {
            "codex": self.root / ".codex/AGENTS.md",
            "claude": self.root / ".claude/CLAUDE.md",
            "agy": self.root / ".gemini/GEMINI.md",
        }
        for ruta in self.destinos.values():
            ruta.parent.mkdir()
        (self.root / ".gemini/config").mkdir()
        self.enterContext(patch.dict(os.environ, ADEVV_HOME=str(self.root / ".adevv")))
        for key in ("CODEX_HOME", "CLAUDE_HOME", "CLAUDE_CONFIG_DIR", "AGY_HOME", "ORQUESTAR_PASO"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.bucles = self.enterContext(patch.object(sync.processes, "hay_bucles_en_marcha", return_value=[]))
        self.origen = self.root / ".adevv/versions/1.5.3"
        self.plantilla = self.origen / "adevv/reglas_globales.md"
        self.plantilla.parent.mkdir(parents=True)
        fuente = Path(__file__).resolve().parents[1] / "adevv"
        shutil.copyfile(fuente / "sync.py", self.origen / "adevv/sync.py")
        for nombre in ("task-dev", "bug-fix", "task-add", "bug-add", "commit"):
            destino = self.origen / "skills" / nombre
            destino.mkdir(parents=True)
            shutil.copyfile(fuente.parent / "skills" / nombre / "SKILL.md", destino / "SKILL.md")
        self.plantilla.write_text("Regla de prueba", encoding="utf-8")
        store.set_active_info({"version": "1.5.3", "origen": "publicada"})

    def test_instalacion_sobre_perfiles_personales_y_actualizacion_desde_version_entrante(self):
        personal = b"\xef\xbb\xbf# Personal\r\nRegla propia sin salto final"
        for ruta in self.destinos.values():
            ruta.write_bytes(personal)
        self.assertEqual(cli.comando_instalar(False, io.StringIO(), io.StringIO()), 0)
        for clave, ruta in self.destinos.items():
            original = ruta.read_bytes()
            self.assertTrue(original.startswith(personal))
            self.assertIn(b"Regla de prueba", original)
            self.assertNotIn(ruta.name, store.get_sync_registry(clave)["files"])
            ruta.write_bytes(original + b"\r\nNota posterior")
        for estado in sync.sincronizar_destinos().values():
            self.assertTrue(estado["sin_cambios"])
        nueva = self.origen.with_name("1.5.4")
        shutil.copytree(self.origen, nueva)
        (nueva / "adevv/reglas_globales.md").write_text("Regla revisada", encoding="utf-8")
        with patch.object(updater, "limpiar_versiones_antiguas"):
            self.assertEqual(updater._activar_version_publicada(nueva, "1.5.4", None), (True, "OK", []))
        for ruta in self.destinos.values():
            contenido = ruta.read_bytes()
            self.assertTrue(contenido.startswith(personal))
            self.assertTrue(contenido.endswith(b"\r\nNota posterior"))
            self.assertEqual(contenido.count(b"Regla revisada"), 1)
            self.assertNotIn(b"Regla de prueba", contenido)
            self.assertNotIn(b"\n", contenido.replace(b"\r\n", b""))

    def test_intervencion_manual_y_marcadores_ambiguos(self):
        sync.sincronizar_destinos()
        ruta = self.destinos["codex"]
        original = ruta.read_bytes()
        for contenido in (
            original.replace(b"de prueba", b"manual"),
            original + original,
            original.split(b"Regla")[0],
            b"\xff",
        ):
            ruta.write_bytes(contenido)
            resultado = sync.sincronizar_destinos()["codex"]
            self.assertEqual(resultado["estado"], sync.EstadoDestino.INCOMPLETO)
            self.assertIn("AGENTS.md", resultado["conflictos"])
            self.assertEqual(ruta.read_bytes(), contenido)
            self.assertIn("AGENTS.md", sync.sincronizar_destinos(forzar=True)["codex"]["conflictos"])
            self.assertEqual(ruta.read_bytes(), contenido)

    def test_instala_regla_real_con_version_previa_y_repara_archivo_ausente(self):
        fuente = Path(__file__).resolve().parents[1] / "adevv/reglas_globales.md"
        shutil.copyfile(fuente, self.plantilla)
        store.set_sync_registry("codex", {"version": "1.5.2", "files": {}})
        sync.sincronizar_destinos()
        for clave, ruta in self.destinos.items():
            texto = ruta.read_text(encoding="utf-8")
            for dato in (
                "task_config.yaml",
                "PROJECT.md",
                "bug-add",
                "task-add",
                "bug-fix",
                "task-dev",
                "adevv comprobar <ID>",
                "main",
                "aprobación humana explícita",
                "start-version",
                "commit",
                "release",
            ):
                self.assertIn(dato, texto)
            self.assertEqual(texto.count("<!-- adevv:inicio -->"), 1)
            self.assertIn("commit local sin pedir aprobación", texto)
            skill = sync.get_target_base(clave) / "skills/commit/SKILL.md"
            instrucciones = skill.read_text(encoding="utf-8")
            self.assertIn("commit local sin pedir aprobación", instrucciones)
            self.assertIn("adevv comprobar <ID>", instrucciones)
            for reglas in (texto, instrucciones):
                self.assertIn("git push", reglas)
                self.assertIn("autorización expresa", reglas)
            self.assertNotIn("propuesta → aprobación", instrucciones)
            self.assertEqual(store.get_sync_registry(clave)["version"], "1.5.3")
        ruta = self.destinos["codex"]
        ruta.unlink()
        self.assertEqual(sync.obtener_estado_destino("codex", "1.5.3")["estado"], sync.EstadoDestino.DESFASADO)
        self.assertFalse(ruta.exists())
        with patch.object(updater, "limpiar_versiones_antiguas"):
            cli._resincronizar_desfasados_al_arrancar(io.StringIO(), io.StringIO())
        self.assertIn("adevv comprobar <ID>", ruta.read_text(encoding="utf-8"))

    def test_cambio_durante_sincronizacion_no_pisa_archivo_ni_actualiza_huella(self):
        ruta = self.destinos["codex"]
        ruta.write_bytes(b"Preferencias")
        escribir = sync._escribir_regla

        def simular_edicion(regla):
            if regla.ruta == ruta:
                ruta.write_bytes(b"Otros cambios")
            escribir(regla)

        with patch.object(sync, "_escribir_regla", side_effect=simular_edicion):
            resultado = sync.sincronizar_destinos()["codex"]
        self.assertIn("AGENTS.md", resultado["conflictos"])
        self.assertEqual(ruta.read_bytes(), b"Otros cambios")
        self.assertFalse(store.get_sync_registry("reglas-codex"))

    def test_instalador_anterior_no_descarta_la_huella_al_reescribir_su_registro(self):
        sync.sincronizar_destinos()
        for clave in self.destinos:
            previo = store.get_sync_registry(clave)
            # La CLI 1.5.2 vuelve a guardar solo estos dos campos al terminar instalar.
            store.set_sync_registry(clave, {"version": previo["version"], "files": previo["files"]})
        self.plantilla.write_text("Nueva política", encoding="utf-8")
        for clave, resultado in sync.sincronizar_destinos().items():
            self.assertEqual(resultado["conflictos"], [])
            self.assertIn("Nueva política", self.destinos[clave].read_text(encoding="utf-8"))

    def test_cli_actual_completa_activacion_aplazada_por_cli_anterior(self):
        # La CLI antigua considera al día las skills aunque no se hayan escrito las reglas.
        for clave in self.destinos:
            store.set_sync_registry(clave, {"version": "1.5.3", "files": {}})
        self.bucles.return_value = [{"tipo": "bucle", "pid": 42, "cwd": "proyecto"}]
        with patch.object(updater, "limpiar_versiones_antiguas"):
            self.assertEqual(cli.main_cli(["--version"], io.StringIO(), io.StringIO()), 0)
            self.assertFalse(any(p.exists() for p in self.destinos.values()))
            self.bucles.return_value = []
            self.assertEqual(cli.main_cli(["--version"], io.StringIO(), io.StringIO()), 0)
        for clave, ruta in self.destinos.items():
            self.assertIn("Regla de prueba", ruta.read_text(encoding="utf-8"))
            self.assertIn(os.path.normcase(ruta), store.get_sync_registry("reglas-" + clave))

    def _preparar_vuelta_a_152(self):
        anterior = self.origen.with_name("1.5.2")
        shutil.copytree(self.origen, anterior)
        (anterior / "adevv/reglas_globales.md").unlink()
        (anterior / "pyproject.toml").write_text('version = "1.5.2"', encoding="utf-8")
        (anterior / "skills/commit/SKILL.md").write_text("Pedir aprobación", encoding="utf-8")
        # El sincronizador entrante de 1.5.2 desconoce las reglas globales.
        (anterior / "adevv/sync.py").write_text("def sincronizar_destinos(**kwargs): return {}", encoding="utf-8")
        self.enterContext(patch.object(updater, "limpiar_versiones_antiguas"))
        self.enterContext(patch.object(updater, "detectar_procesos_adevv", return_value=[]))
        catalogo = (["1.5.2", "1.5.3"], {}, None)
        self.enterContext(patch.object(updater, "consultar_versiones_publicadas", return_value=catalogo))
        store.set_config({"auto_update": False})
        shutil.copyfile(Path(sync.__file__).with_name("reglas_globales.md"), self.plantilla)
        self.assertEqual(cli.main_cli(["instalar"], io.StringIO(), io.StringIO()), 0)

    def test_volver_a_152_retira_solo_el_bloque_en_los_tres_destinos(self):
        for ruta in self.destinos.values():
            ruta.write_bytes(b"\xef\xbb\xbf# Personal\r\nSin salto")
        self._preparar_vuelta_a_152()
        esperado = {}
        for clave, ruta in self.destinos.items():
            contenido = ruta.read_bytes() + b"Nota posterior\r\n"
            ruta.write_bytes(contenido)
            self.assertIn("commit local sin pedir aprobación", contenido.decode())
            esperado[clave] = contenido.split(b"<!-- adevv:inicio -->")[0] + contenido.split(b"<!-- adevv:fin -->")[1]
        self.assertEqual(cli.main_cli(["actualizar", "1.5.2"], io.StringIO(), io.StringIO()), 0)
        for clave, ruta in self.destinos.items():
            self.assertEqual(ruta.read_bytes(), esperado[clave])
            self.assertFalse(store.get_sync_registry("reglas-" + clave))
            skill = sync.get_target_base(clave) / "skills/commit/SKILL.md"
            self.assertEqual(skill.read_text(encoding="utf-8"), "Pedir aprobación")
            self.assertEqual(sync.obtener_estado_destino(clave, "1.5.2")["estado"], sync.EstadoDestino.SINCRONIZADO)
        salida = io.StringIO()
        self.assertEqual(cli.main_cli(["instalar"], salida, io.StringIO()), 0)
        self.assertEqual(salida.getvalue().count("sin cambios"), 3)
        self.assertEqual(cli.main_cli(["--version"], salida, io.StringIO()), 0)
        for clave, ruta in self.destinos.items():
            self.assertIn(f"{sync.DESTINOS[clave]['nombre']} 1.5.2\n", salida.getvalue())
            self.assertEqual(ruta.read_bytes(), esperado[clave])

    def test_vuelta_aplazada_conserva_bloque_editado_incluso_al_forzar(self):
        self._preparar_vuelta_a_152()
        ruta = self.destinos["codex"]
        editado = ruta.read_bytes().replace(b"commit local", b"commit manual")
        ruta.write_bytes(editado)
        self.bucles.return_value = [{"tipo": "bucle", "pid": 42, "cwd": "proyecto"}]
        self.assertEqual(cli.main_cli(["actualizar", "1.5.2"], io.StringIO(), io.StringIO()), 0)
        self.assertIn(b"adevv:inicio", self.destinos["agy"].read_bytes())
        self.bucles.return_value = []
        salida = io.StringIO()
        self.assertEqual(cli.main_cli(["instalar", "--forzar"], salida, io.StringIO()), 0)
        self.assertIn("conflicto: AGENTS.md", salida.getvalue())
        self.assertEqual(ruta.read_bytes(), editado)
        self.assertEqual(sync.obtener_estado_destino("codex", "1.5.2")["estado"], sync.EstadoDestino.INCOMPLETO)
        for clave in ("agy", "claude"):
            self.assertNotIn(b"adevv:inicio", self.destinos[clave].read_bytes())
            self.assertEqual(sync.obtener_estado_destino(clave, "1.5.2")["estado"], sync.EstadoDestino.SINCRONIZADO)

    def test_vuelta_avisa_si_falta_la_huella_y_retira_ambas_reglas_de_codex(self):
        self._preparar_vuelta_a_152()
        codex = self.destinos["codex"]
        override = codex.with_name("AGENTS.override.md")
        override.write_bytes(b"Preferencias")
        sync.sincronizar_destinos()
        self.assertIn(b"adevv:inicio", override.read_bytes())
        claude = self.destinos["claude"]
        intacto = claude.read_bytes()
        store.set_sync_registry("reglas-claude", {})
        avisos = io.StringIO()
        # Aislar la activación del arranque, que podría readoptar la plantilla 1.5.3 idéntica.
        self.assertEqual(cli.comando_actualizar("1.5.2", io.StringIO(), avisos), 0)
        self.assertIn("Claude Code: conflicto en CLAUDE.md", avisos.getvalue())
        self.assertEqual(claude.read_bytes(), intacto)
        self.assertNotIn(b"adevv:inicio", codex.read_bytes())
        self.assertEqual(override.read_bytes().strip(), b"Preferencias")
        self.assertFalse(store.get_sync_registry("reglas-codex"))

    def test_migra_huella_por_nombre_al_actualizar_y_retirar(self):
        sync.sincronizar_destinos()
        for clave, ruta in self.destinos.items():
            registro = store.get_sync_registry("reglas-" + clave)
            store.set_sync_registry("reglas-" + clave, {ruta.name: registro[os.path.normcase(ruta)]})
        self.plantilla.write_text("Regla nueva", encoding="utf-8")
        store.set_config({"disabled_targets": ["claude"]})
        sync.sincronizar_destinos()
        self.assertIn(b"Regla nueva", self.destinos["codex"].read_bytes())
        self.assertNotIn("AGENTS.md", store.get_sync_registry("reglas-codex"))
        store.set_config({"disabled_targets": []})
        self.plantilla.unlink()
        for clave, resultado in sync.sincronizar_destinos().items():
            self.assertEqual(resultado["conflictos"], [])
            self.assertFalse(store.get_sync_registry("reglas-" + clave))
            self.assertNotIn(b"adevv:inicio", self.destinos[clave].read_bytes())

    def test_perfiles_del_mismo_arnes_actualizan_sus_bloques_independientemente(self):
        perfiles = [self.destinos["codex"].parent, self.root / "otro codex"]
        perfiles[1].mkdir()
        for texto in ("Primera regla", "Segunda regla"):
            self.plantilla.write_text(texto, encoding="utf-8")
            for perfil in perfiles:
                os.environ["CODEX_HOME"] = str(perfil)
                resultado = sync.sincronizar_destinos()["codex"]
                self.assertEqual(resultado["estado"], sync.EstadoDestino.SINCRONIZADO)
                self.assertIn(texto, (perfil / "AGENTS.md").read_text(encoding="utf-8"))

    def test_ignora_enlaces_incluso_al_forzar(self):
        ruta = self.destinos["claude"]
        ruta.write_bytes(b"Privado")
        with patch.object(sync, "es_enlace", side_effect=lambda p: p == ruta):
            resultado = sync.sincronizar_destinos(forzar=True)["claude"]
        self.assertEqual(resultado["estado"], sync.EstadoDestino.INCOMPLETO)
        self.assertEqual(ruta.read_bytes(), b"Privado")

    def test_destinos_personalizados_override_y_espera(self):
        perfiles = {"CODEX_HOME": "codex", "CLAUDE_CONFIG_DIR": "claude", "AGY_HOME": "agy"}
        for variable, carpeta in perfiles.items():
            (self.root / carpeta).mkdir()
            os.environ[variable] = str(self.root / carpeta)
        override = self.root / "codex/AGENTS.override.md"
        override.write_text("Instrucciones preferentes", encoding="utf-8")
        store.set_config({"disabled_targets": ["agy"]})
        self.bucles.return_value = [True]
        sync.sincronizar_destinos(forzar=True)
        self.assertEqual(override.read_text(encoding="utf-8"), "Instrucciones preferentes")
        self.assertFalse((self.root / "claude/CLAUDE.md").exists())
        self.bucles.return_value = []
        sync.sincronizar_destinos()
        self.assertIn("Regla de prueba", override.read_text(encoding="utf-8"))
        self.assertFalse((self.root / "codex/AGENTS.md").exists())
        self.assertIn("Regla de prueba", (self.root / "claude/CLAUDE.md").read_text(encoding="utf-8"))
        self.assertEqual(list((self.root / "agy").iterdir()), [])
        self.assertFalse(any(p.exists() for p in self.destinos.values()))
