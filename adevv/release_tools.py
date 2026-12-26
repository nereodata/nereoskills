"""Herramientas de validacion de lanzamiento y etiquetado para adevv."""

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

from adevv import inventario
from adevv.yaml_lite import load_yaml
from adevv.revisiones import EVIDENCIAS, clave_version, ejecutar_preflight_worktree, pendientes_cierre
from adevv.revision_documental import motivo_bloqueo

try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        tomllib = None


class ReleaseValidationError(ValueError):
    """Error de validacion antes de publicar una version."""

    pass


class RevisionDocumentalPendiente(ReleaseValidationError):
    """El estado documental del árbol candidato impide publicar."""


def _get_git_env() -> dict[str, str]:
    """Variables de entorno para ejecucion no interactiva de Git."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def _read_package_version(repo_dir: Path) -> str:
    """Obtiene la version declarada en pyproject.toml del repositorio."""
    pyproject_path = repo_dir / "pyproject.toml"
    if not pyproject_path.exists():
        raise ReleaseValidationError(f"No se encontro pyproject.toml en {repo_dir}")

    content = pyproject_path.read_text(encoding="utf-8")
    if tomllib:
        try:
            data = tomllib.loads(content)
            version = data.get("project", {}).get("version")
            if version:
                return str(version).strip()
        except Exception:
            pass

    m = re.search(r'version\s*=\s*"([^"]+)"', content)
    if m:
        return m.group(1).strip()

    raise ReleaseValidationError(f"No se pudo determinar la version en {pyproject_path}")


def _get_origin_url(repo_dir: Path, explicit_origin: str | None = None) -> str:
    """Determina la URL o ruta del remoto de origen."""
    if explicit_origin:
        return explicit_origin

    res = subprocess.run(
        ["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        env=_get_git_env(),
    )
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()

    return "origin"


def obtener_versiones_publicadas(origin_url: str) -> List[str]:
    """Consulta las versiones publicadas (etiquetas anotadas vX.Y.Z) en el origen remoto."""
    from adevv.updater import consultar_versiones_publicadas

    versiones, _, _ = consultar_versiones_publicadas(origin_url=origin_url)
    return versiones


def _compute_next_patch(tag_str: str) -> str:
    """Calcula el siguiente numero patch vX.Y.(Z+1)."""
    clean = tag_str.lstrip("vV")
    parts = clean.split(".")
    if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit() and parts[2].isdigit():
        major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
        return f"v{major}.{minor}.{patch + 1}"
    return f"{tag_str}.1"


def _configuracion(repo_dir: Path, cfg: dict | None = None) -> dict:
    """Lee la configuración del proyecto salvo que el llamante ya la tenga."""
    if cfg is not None:
        return cfg
    path = repo_dir / "task_config.yaml"
    return (load_yaml(path) or {}) if path.exists() else {}


def _ejecutar(root, args, shell=False, timeout=120):
    """Ejecuta una operación no interactiva y acotada con errores visibles."""
    env = {**_get_git_env(), "GIT_MERGE_AUTOEDIT": "no"}
    result = subprocess.run(
        args,
        cwd=root,
        env=env,
        shell=shell,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode:
        raise RuntimeError((result.stdout + result.stderr).strip() or f"Error: {args}")
    return result.stdout.strip()


def _git(root, *args):
    """Ejecuta Git en la raíz indicada con un límite de 120 segundos."""
    return _ejecutar(root, ["git", *args])


def motivo_apertura(repo_dir, rama, objetivo):
    """Bloquea la apertura de una versión mientras falte cerrar la anterior."""
    root = Path(repo_dir)
    try:
        inventario.comprobar_principal(root)
    except ValueError as error:
        return str(error)
    if rama != "main":
        return f"Estás en {rama}. Cierra la versión en curso y vuelve a main antes de abrir {objetivo}."
    anterior = clave_version((inventario.configuracion(root).get("project") or {}).get("version"))
    if not anterior:
        return "Falta una versión válida en task_config.yaml (project.version)."
    nueva = clave_version(objetivo)
    if not nueva:
        return f"No se puede abrir la versión inválida {objetivo}."
    pendientes = pendientes_cierre(root, objetivo, apertura=True)
    if pendientes:
        return "No se puede abrir " + objetivo + ": " + "; ".join(pendientes)
    ramas = _git(
        root, "for-each-ref", "--no-merged=main", "--format=%(refname:short)", "refs/heads/release", "refs/heads/hotfix"
    )
    for rama_previa in ramas.splitlines():
        vk = clave_version(rama_previa.partition("/")[2])
        if vk and vk < nueva:
            tag = f"v{'.'.join(map(str, vk))}"
            etiquetada = _git(root, "tag", "--merged", "main", "--list", tag, "--format=%(objecttype)") == "tag"
            publicada = etiquetada and _git(root, "rev-parse", f"{rama_previa}^{{tree}}") == _git(
                root, "rev-parse", f"{tag}^{{tree}}"
            )
            if not publicada:
                return f"Cierra e integra {rama_previa} en main antes de abrir {objetivo}."
    if anterior == (0, 0, 0):
        return ""
    etiqueta = f"v{'.'.join(map(str, anterior))}"
    cerrada = _git(root, "tag", "--merged", "main", "--list", etiqueta, "--format=%(objecttype)") == "tag"
    if anterior > nueva or (anterior == nueva and cerrada):
        return f"{objetivo} ya no es una versión nueva en main. Revisa las fichas que le quedan asignadas."
    # La apertura ya comprobó el trabajo pendiente. Una etiqueta integrada
    # conserva las exenciones que admitía el motor que publicó esa versión.
    if anterior < nueva and not cerrada:
        return f"Cierra y etiqueta {etiqueta} en main antes de abrir {objetivo}."
    return ""


def validar_publicacion(
    repo_dir: Path, target_tag: str, origin_url: str | None = None, *, cfg: dict | None = None
) -> Tuple[bool, str]:
    """Valida versiones, manifiestos, changelog y etiquetas antes de publicar."""
    repo_dir = Path(repo_dir).resolve()
    config = _configuracion(repo_dir, cfg)
    if not re.fullmatch(r"v\d+\.\d+\.\d+", target_tag):
        raise ReleaseValidationError("La etiqueta debe tener formato vX.Y.Z.")
    norm_target = target_tag[1:]
    motivo_documental = motivo_bloqueo(repo_dir, target_tag)
    if motivo_documental:
        raise RevisionDocumentalPendiente(motivo_documental)
    if (repo_dir / "pyproject.toml").exists() or not config:
        pkg_ver = _read_package_version(repo_dir)
        if pkg_ver != norm_target:
            raise ReleaseValidationError(f"La versión del paquete ({pkg_ver}) no coincide con {target_tag}.")
    declared = str((config.get("project") or {}).get("version", "")).lstrip("vV")
    if config and declared != norm_target:
        raise ReleaseValidationError("Versión desalineada del manifiesto task_config.yaml.")
    pendientes = pendientes_cierre(repo_dir, target_tag, config, arquitectura=True)
    if pendientes:
        raise ReleaseValidationError("Cierre pendiente de revisión/trabajo:\n" + "\n".join(pendientes))
    remote_origin = _get_origin_url(repo_dir, origin_url)
    try:
        remote_tags = _ejecutar(repo_dir, ["git", "ls-remote", "--tags", remote_origin], timeout=5)
    except subprocess.TimeoutExpired as error:
        raise ReleaseValidationError(f"Timeout al consultar etiquetas remotas en {remote_origin}.") from error
    except RuntimeError as error:
        raise ReleaseValidationError(f"No se pudieron consultar etiquetas remotas: {error}") from error
    refs = [line.split()[-1] for line in remote_tags.splitlines() if line.strip()]
    if f"refs/tags/{target_tag}" in refs or f"refs/tags/{target_tag}^{{}}" in refs:
        raise ReleaseValidationError(f"{target_tag} ya está publicada: publica {_compute_next_patch(target_tag)}.")
    if _git(repo_dir, "tag", "--list", target_tag):
        raise ReleaseValidationError("La etiqueta local ya existe.")
    if (repo_dir / "task_config.yaml").exists():
        script = Path(__file__).resolve().parents[1] / "skills/release/scripts/check_manifests_versions.py"
        try:
            _ejecutar(repo_dir, [sys.executable, str(script), "--dir", str(repo_dir)])
        except RuntimeError as error:
            raise ReleaseValidationError(f"Versión desalineada del manifiesto: {error}") from error
    changelog = repo_dir / "CHANGELOG.md"
    if not changelog.exists() or not re.search(
        r"^##\s+\[?v?" + re.escape(norm_target) + r"\]?(?:\s|$)", changelog.read_text(encoding="utf-8"), re.MULTILINE
    ):
        raise ReleaseValidationError("Falta el changelog de la versión.")
    return True, "OK"


def publicar_version(
    repo_dir: Path, target_tag: str, origin_url: str | None = None, *, rama: str | None = None, cfg: dict | None = None
) -> None:
    """Valida la integración en la carpeta principal y publica main y etiqueta juntas."""
    root = Path(repo_dir).resolve()
    if not (root / ".git").exists():
        pendientes = pendientes_cierre(root, target_tag, cfg)
        raise ReleaseValidationError("\n".join(["Publica desde la carpeta principal del repositorio.", *pendientes]))
    try:
        inventario.comprobar_principal(root)
        rama_inicial = _git(root, "branch", "--show-current")
        inventario.comprobar_rama(rama_inicial, inventario.configuracion(root), target_tag)
    except ValueError as error:
        raise ReleaseValidationError(str(error)) from error
    if rama and rama != rama_inicial:
        raise ReleaseValidationError(f"Activa {rama} antes de publicar.")
    rama = rama_inicial
    config = _configuracion(root, cfg)
    validar_publicacion(root, target_tag, origin_url, cfg=config)
    if _git(root, "status", "--porcelain"):
        raise ReleaseValidationError("El árbol está sucio.")
    original = _git(root, "rev-parse", "refs/heads/main")
    release = _git(root, "rev-parse", rama)
    remote = origin_url or "origin"
    remoto = _git(root, "ls-remote", remote, "refs/heads/main").split()
    if not remoto:
        raise ReleaseValidationError("No existe main en el remoto.")
    _git(root, "fetch", "--no-tags", "--no-write-fetch-head", remote, remoto[0])
    created_tag = False
    _git(root, "switch", "--detach", original)
    try:
        _git(root, "merge", "--ff-only", remoto[0])
        try:
            _git(root, "merge", "--no-ff", release, "-m", f"chore(release): {target_tag}")
        except RuntimeError:
            if (root / _git(root, "rev-parse", "--git-path", "MERGE_HEAD")).exists():
                _git(root, "merge", "--abort")
            raise
        try:
            validar_publicacion(root, target_tag, origin_url)
        except RevisionDocumentalPendiente as exc:
            raise RevisionDocumentalPendiente(
                f"El árbol integrado requiere otro dictamen. Incorpora main a la rama candidata antes de volver a "
                f"ejecutar la revisión de {target_tag}."
            ) from exc
        config = _configuracion(root, cfg)
        timeout = (config.get("release") or {}).get("preflight_timeout", 600)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout < float("inf"):
            raise ReleaseValidationError("release.preflight_timeout debe ser positivo y finito (segundos).")
        for command in (config.get("release") or {}).get("preflight", []):
            try:
                try:
                    _git(root, "check-ignore", "--quiet", "--", EVIDENCIAS)
                    guardar = True
                except RuntimeError:
                    guardar = False
                ejecutar_preflight_worktree(root, root, command, _ejecutar, timeout=timeout, guardar_evidencia=guardar)
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                raise RuntimeError(f"Fallo de preflight: {error}") from error
        if _git(root, "status", "--porcelain"):
            raise RuntimeError("El preflight dejó cambios en la carpeta principal.")
        _git(root, "tag", "-a", target_tag, "-m", f"Release {target_tag}")
        created_tag = True
        commit = _git(root, "rev-parse", "HEAD")
        _git(
            root,
            "push",
            "--atomic",
            remote,
            f"{commit}:refs/heads/main",
            f"refs/tags/{target_tag}:refs/tags/{target_tag}",
        )
    except BaseException as error:
        try:
            if created_tag:
                _git(root, "tag", "-d", target_tag)
            if _git(root, "status", "--porcelain"):
                raise RuntimeError("La carpeta principal conserva cambios pendientes. Revisa git status.")
            _git(root, "switch", rama_inicial)
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as restauracion:
            raise RuntimeError(f"{error}\n{restauracion}") from error
        raise
    try:
        _git(root, "update-ref", "refs/heads/main", commit, original)
        _git(root, "checkout", "main")
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"{target_tag} publicada; falta completar el cierre local: {error}") from error
