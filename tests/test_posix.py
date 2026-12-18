"""B-ADV-0038. Terminación real de un arnés y su hijo con salida redirigida."""

import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

from skills.orquestar import perfiles


# El hijo informa de su identidad antes de que el arnés pueda emitir el evento
# final. Ningún descriptor de salida heredado lo mantiene unido al supervisor.
ARNES = """
import os, time
lectura, escritura = os.pipe()
if os.fork() == 0:
    os.close(lectura)
    with open(os.devnull, 'wb') as nulo:
        os.dup2(nulo.fileno(), 1)
        os.dup2(nulo.fileno(), 2)
    with open('hijo', 'w') as f:
        print(os.getpid(), os.getppid(), os.getpgrp(), file=f)
    os.write(escritura, b'1')
    os.close(escritura)
    time.sleep(30)
    os._exit(0)
os.close(escritura)
assert os.read(lectura, 1) == b'1'
os.close(lectura)
"""


def _estado(pid):
    try:
        os.kill(pid, 0)
        if sys.platform.startswith("linux"):
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except (ProcessLookupError, FileNotFoundError):
        return "ausente"
    return "vivo"


@unittest.skipUnless(os.name == "posix", "requiere grupos y señales POSIX")
class SubprocesoColgadoTests(unittest.TestCase):
    def comprobar_cierre(self, evento, esperado):
        grupo = os.getpgrp()
        with tempfile.TemporaryDirectory() as carpeta:
            root = Path(carpeta)
            script = ARNES + evento + "\ntime.sleep(30)"
            codigo, metricas, salida = perfiles.lanzar(
                [sys.executable, "-S", "-c", script],
                root,
                harness="codex",
                timeout=8 if evento else 3,
                gracia_cierre=0.15,
            )
            self.assertEqual(codigo, esperado, salida)
            self.assertEqual(bool(metricas.get("timeout")), esperado == 124)
            if evento:
                self.assertTrue(metricas.get("cierre_forzado"))
                self.assertLess(metricas["duracion_s"], 8)
            self.assertTrue((root / "hijo").is_file(), salida)
            hijo, padre, grupo_hijo = map(int, (root / "hijo").read_text().split())
            self.assertEqual(grupo_hijo, padre)
            self.assertNotEqual(grupo_hijo, grupo)
            self.assertEqual(os.getpgrp(), grupo)
            limite = time.monotonic() + 2
            while (estado := _estado(hijo)) not in ("ausente", "Z") and time.monotonic() < limite:
                time.sleep(0.02)
            self.assertIn(estado, ("ausente", "Z"), f"El hijo {hijo} sigue activo")

    def test_timeout_termina_el_grupo(self):
        self.comprobar_cierre("", 124)

    def test_gracia_tras_json_termina_el_grupo(self):
        self.comprobar_cierre("""print('{"type":"turn.completed"}', flush=True)""", 0)
