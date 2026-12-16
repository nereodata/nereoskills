"""Comprobaciones y commit local del trabajo entregado por un agente sin acceso al índice."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from adevv._build import is_symlink_or_junction


class EntregaError(RuntimeError):
    """El motor debe detenerse y conservar el trabajo para su inspección."""


def _ejecutar(root, cmd, entrada=None, indice=None):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    if indice is not None:
        env["GIT_INDEX_FILE"] = str(indice)
    try:
        p = subprocess.run(
            cmd,
            cwd=root,
            input=entrada,
            capture_output=True,
            timeout=120,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise EntregaError(str(exc)) from exc
    if p.returncode:
        detalle = (p.stderr or p.stdout).decode("utf-8", errors="replace").strip()
        raise EntregaError(detalle[:800] or f"Error {p.returncode} en {cmd[0]}")
    return p.stdout


def _git(root, *args, entrada=None, indice=None):
    return _ejecutar(root, ["git", "--literal-pathspecs", *args], entrada, indice)


def _referencia(root):
    rama = _git(root, "symbolic-ref", "--short", "HEAD").decode().strip()
    return rama, _git(root, "rev-parse", "--verify", "HEAD").decode().strip()


def cambios(root):
    datos = _git(
        root, "status", "--porcelain=v1", "--no-renames", "-z", "--untracked-files=all", "--ignore-submodules=none"
    )
    return {os.fsdecode(f[3:]): f[:2] for f in datos.split(b"\0") if f}


def iniciar(root, rama, *, semilla=None):
    """Solo tomar posesión de un árbol limpio en la rama que eligió el selector."""
    ref = _referencia(root)
    if ref[0] != rama:
        raise EntregaError(f"Se esperaba la rama {rama}, está activa {ref[0]}")
    pendientes = cambios(root)
    if semilla is not None and pendientes == {semilla.relative_to(root).as_posix(): b"??"}:
        comprobar_ruta(root, semilla)
        if _git(root, "log", "-1", "--format=%s").strip() == b"chore: inicializar proyecto":
            return ref
    if pendientes:
        raise EntregaError(f"Hay cambios previos en {next(iter(pendientes))}")
    return ref


def verificar_referencia(root, ref):
    if _referencia(root) != ref:
        raise EntregaError("La rama o HEAD cambió durante el paso")


def abrir_rama(root, ref, version):
    verificar_referencia(root, ref)
    if ref[0] != "main" or not re.fullmatch(r"v\d+\.\d+(?:\.\d+)?", version):
        raise EntregaError(f"No se puede abrir {version} desde {ref[0]}")
    prefijo = "hotfix" if version.count(".") == 2 else "release"
    rama = f"{prefijo}/{version}"
    _git(root, "switch", "-c", rama)
    return rama, ref[1]


def comprobar_ruta(root: Path, ruta: Path):
    if not ruta.is_relative_to(root) or not ruta.resolve().is_relative_to(root.resolve()):
        raise EntregaError(f"Ruta fuera del proyecto: {ruta}")
    actual = root
    for parte in ruta.relative_to(root).parts:
        actual = actual / parte
        nombre = parte.casefold()
        if (
            nombre in {".git", ".env", ".gitmodules", ".ssh"}
            or nombre.startswith(".env.")
            or nombre.endswith((".key", ".pem", ".pfx", ".p12"))
            or parte == ".."
            or is_symlink_or_junction(actual)
            or (actual.is_dir() and (actual / ".git").exists())
        ):
            raise EntregaError(f"Ruta protegida o enlace: {ruta.relative_to(root)}")
    if ruta.exists() and not ruta.is_file():
        raise EntregaError(f"Ruta no regular: {ruta}")


def confirmar(root, ref, mensaje, *, permitidas=None, ficha=None, carpetas=()):
    """Valida el delta y confirma únicamente rutas literales, incluidas altas y bajas."""
    verificar_referencia(root, ref)
    delta = cambios(root)
    exigidas = permitidas if permitidas is not None else ({ficha} if ficha else set())
    for ruta in exigidas:
        rel = ruta.relative_to(root).as_posix()
        if rel not in delta and not _git(root, "ls-files", "-z", "--", rel):
            raise EntregaError(f"Git no puede confirmar la ruta ignorada {rel}")
    if not delta:
        return ""
    python = []
    for rel, estado in delta.items():
        ruta = root / rel
        comprobar_ruta(root, ruta)
        if estado not in {b" M", b" D", b"??"}:
            raise EntregaError(f"Índice modificado o conflicto en {rel}")
        if permitidas is not None and ruta not in permitidas:
            raise EntregaError(f"Cambio ajeno a la revisión: {rel}")
        if carpetas and ruta != ficha and any(ruta.is_relative_to(c) for c in carpetas):
            raise EntregaError(f"El paso no puede confirmar otra ficha o revisión: {rel}")
        if rel.endswith(".py") and ruta.is_file():
            python.append(rel)
    if _referencia(root) != ref or cambios(root) != delta:
        raise EntregaError("Cambió el árbol durante la validación")
    rutas = b"".join(os.fsencode(rel) + b"\0" for rel in delta)
    opciones = ("--pathspec-from-file=-", "--pathspec-file-nul")
    _git(root, "add", "-A", *opciones, entrada=rutas)
    staged = _git(root, "diff", "--cached", "--name-only", "--no-renames", "-z")
    if set(staged.split(b"\0")) != set(rutas.split(b"\0")) or _referencia(root) != ref:
        raise EntregaError("Cambió la referencia o el índice antes del commit")
    indice = _git(root, "write-tree")
    try:
        if python and shutil.which("ruff"):
            _ejecutar(root, [sys.executable, "-I", "-m", "ruff", "check", "--no-fix", "--no-cache", "--", *python])
        _git(root, "-c", "core.whitespace=cr-at-eol", "diff", "--cached", "--check")
        # Confirmar la instantánea validada. --only volvería a leer los archivos del disco.
        git_dir = os.fsdecode(_git(root, "rev-parse", "--absolute-git-dir").strip())
        with tempfile.TemporaryDirectory(dir=git_dir, prefix="adevv-entrega-") as temporal:
            privado = Path(temporal) / "index"
            _git(root, "read-tree", indice.decode().strip(), indice=privado)
            if (
                _git(root, "diff", "--name-only", "-z")
                or _git(root, "write-tree") != indice
                or _referencia(root) != ref
            ):
                raise EntregaError("Cambió el contenido antes del commit")
            _git(root, "commit", "-qm", mensaje, indice=privado)
    except EntregaError:
        if _referencia(root) == ref and _git(root, "write-tree") == indice:
            _git(root, "restore", "--staged", *opciones, entrada=rutas)
        raise
    rama, sha = _referencia(root)
    padre = _git(root, "rev-parse", "HEAD^").decode().strip()
    confirmadas = _git(root, "diff", "--name-only", "--no-renames", "-z", ref[1], sha)
    if (
        rama != ref[0]
        or padre != ref[1]
        or set(confirmadas.split(b"\0")) != set(rutas.split(b"\0"))
        or _git(root, "rev-parse", "HEAD^{tree}") != indice
        or cambios(root)
    ):
        raise EntregaError(f"Revisa el commit {sha} y el estado del repositorio")
    return sha
