"""Ejecuta la misma colección de unittest en procesos aislados, sin filtrar casos."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
import io
import multiprocessing
import os
from pathlib import Path
import shutil
import sys
import time
import unittest


def casos(suite):
    for caso in suite:
        if isinstance(caso, unittest.TestSuite):
            yield from casos(caso)
        else:
            yield caso.id()


def lotes(ids):
    # Repartir los módulos más costosos. El resto comparte su preparación de clase.
    partes = {"test_orquestar": 5, "test_entrega": 4, "test_revision_documental": 5, "test_backlog": 2}
    por_modulo = defaultdict(list)
    for nombre in ids:
        por_modulo[nombre.partition(".")[0]].append(nombre)
    # Arrancar primero los grupos con más integraciones Git reduce la espera final.
    pesados = (
        "test_revision_documental",
        "test_entrega",
        "test_orquestar",
        "test_cli_commands",
        "test_telegram_gateway",
        "test_install_and_release",
        "test_conversacion_telegram_lectura",
    )
    for modulo in sorted(por_modulo, key=lambda m: pesados.index(m) if m in pesados else len(pesados)):
        cantidad = partes.get(modulo, 1)
        for i in range(min(cantidad, len(por_modulo[modulo]))):
            yield por_modulo[modulo][i::cantidad]


def preparar():
    # Los motores de los repositorios temporales no son agentes del paso que ejecuta la suite.
    os.environ.pop("ORQUESTAR_PASO", None)
    os.environ.pop("ORQUESTAR_ID", None)
    # Ninguna integración del proyecto necesita salir a un servidor Git.
    # Aislar el Git de pruebas de la configuración en línea del proceso padre.
    # En Windows, al restaurar os.environ se pierden valores vacíos de esas parejas.
    os.environ.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_COUNT="0")
    if os.name == "nt" and (git := shutil.which("git")):
        # Git for Windows instala un lanzador en cmd y el binario en mingw64.
        ruta = Path(git).resolve()
        nativo = ruta.parents[1] / "mingw64/bin/git.exe"
        if ruta.parent.name.lower() == "cmd" and nativo.is_file():
            os.environ["PATH"] = str(nativo.parent) + os.pathsep + os.environ["PATH"]


def ejecutar(nombres):
    log = io.StringIO()
    with redirect_stdout(log), redirect_stderr(log):
        suite = unittest.defaultTestLoader.loadTestsFromNames(nombres)
        if list(casos(suite)) != nombres:
            raise RuntimeError(f"No se pudo cargar el lote íntegro: {nombres}")
        resultado = unittest.TextTestRunner(stream=log, verbosity=0).run(suite)
    ok = resultado.wasSuccessful() and resultado.testsRun == len(nombres)
    omitidas = [(caso.id(), motivo) for caso, motivo in resultado.skipped]
    return resultado.testsRun, omitidas, None if ok else log.getvalue()


def main():
    inicio = time.monotonic()
    preparar()
    ids = list(casos(unittest.defaultTestLoader.discover("tests")))
    if not ids or len(ids) != len(set(ids)) or unittest.defaultTestLoader.errors:
        raise RuntimeError(f"Descubrimiento vacío, incompleto o duplicado: {unittest.defaultTestLoader.errors}")
    grupos = list(lotes(ids))
    if sorted(i for grupo in grupos for i in grupo) != sorted(ids):
        raise RuntimeError("La distribución no coincide con la colección descubierta.")
    ejecutadas = 0
    correcto = True
    omitidas = []
    with ProcessPoolExecutor(
        max_workers=min(14, os.cpu_count() or 1), mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        for cantidad, omitidas_grupo, fallo in pool.map(ejecutar, grupos):
            ejecutadas += cantidad
            omitidas.extend(omitidas_grupo)
            if fallo is not None:
                print(fallo, file=sys.stderr)
                correcto = False
    for caso, motivo in omitidas:
        print(f"Omitida: {caso} ({motivo})")
    estado = "OK" if correcto and ejecutadas == len(ids) else "ERROR"
    print(f"{estado} · {ejecutadas}/{len(ids)} pruebas en {time.monotonic() - inicio:.2f} s, {len(omitidas)} omitidas")
    return 0 if correcto and ejecutadas == len(ids) else 1


if __name__ == "__main__":
    sys.exit(main())
