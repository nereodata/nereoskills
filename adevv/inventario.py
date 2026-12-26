"""Inventario de la copia principal y pertenencia a la versión activa."""

from pathlib import Path
import re

from adevv import entrega
from adevv.yaml_lite import load_yaml

CERRADO = {"completed", "cancelled", "superseded", "rejected"}


def clave_version(valor):
    """Devuelve (mayor, menor, parche); la omisión del parche equivale a cero."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", str(valor or "").strip())
    return (int(m[1]), int(m[2]), int(m[3] or 0)) if m else None


def nombre_version(clave):
    """Formatea una tupla (mayor, menor, parche) conservando parches positivos."""
    return f"v{clave[0]}.{clave[1]}" + (f".{clave[2]}" if clave[2] else "")


def carpetas_maestras(root, cfg=None):
    """Directorios configurados de tareas y bugs maestros."""
    root = Path(root)
    if cfg is None:
        cfg = configuracion(root)
    master = (cfg.get("levels") or {}).get("master") or {}
    base = root / master.get("path", "docs/plan/")
    folders = master.get("folders") or {}
    return tuple(base / folders.get(t, master.get(t, t + "/")) for t in ("tasks", "bugs"))


def configuracion(root):
    path = root / "task_config.yaml"
    if not path.is_file():
        return {}
    try:
        cfg = load_yaml(path) or {}
    except Exception as error:
        raise ValueError(f"No se pudo leer task_config.yaml: {error}") from error
    if not isinstance(cfg, dict) or not isinstance(cfg.get("project", {}), dict):
        raise ValueError("Configuración de proyecto inválida en task_config.yaml.")
    return cfg


def comprobar_principal(root):
    if (root / ".git").is_dir():
        if (root / ".git/info/sparse-checkout").is_file():
            archivos = entrega._git(root, "ls-files", "-t", "-z")
            if any(f.startswith(b"S ") for f in archivos.split(b"\0")):
                raise ValueError("Copia parcial (sparse checkout). Recupera la copia principal completa.")
        return
    if (root / ".git").is_file():
        dirs = entrega._git(root, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")
        local, comun = map(Path, dirs.decode().splitlines())
        if local == comun:
            return
    raise ValueError("Trabaja desde la carpeta principal del repositorio.")


def comprobar_rama(rama, cfg, version=None):
    activa = clave_version((cfg.get("project") or {}).get("version"))
    if not activa:
        raise ValueError("Falta una versión activa válida en task_config.yaml (project.version).")
    prefijo, _, declarada = rama.partition("/")
    if prefijo not in ("release", "hotfix") or not declarada.startswith("v") or clave_version(declarada) != activa:
        raise ValueError(
            f"La rama {rama or 'HEAD desacoplado'} no corresponde a la versión activa {nombre_version(activa)}."
        )
    if version is not None and clave_version(version) != activa:
        raise ValueError(f"{version} no coincide con la versión activa {nombre_version(activa)}.")
    return activa


def comprobar_ficha(iid, fm, activa):
    if not fm or fm.get("id") != iid or fm.get("parent_id"):
        raise ValueError(f"No se encontró la ficha maestra {iid} en el inventario local.")
    if clave_version(fm.get("version")) != activa:
        raise ValueError(f"{iid} no pertenece a la versión activa {nombre_version(activa)}.")


def partes_ficha(path):
    """Separa la cabecera YAML conservando el BOM y los delimitadores para la edición."""
    texto = path.read_text(encoding="utf-8")
    return re.match(r"^(\ufeff?---\s*\n)(.*?)(\n---)(.*)$", texto, re.S)


def frontmatter(path):
    partes = partes_ficha(path)
    return (load_yaml(partes[2]) or {}) if partes else {}


def _visibles(root, carpetas):
    """Una consulta al índice local, incluyendo las bajas preparadas respecto a HEAD."""
    comprobar_principal(root)
    rutas = [c.relative_to(root).as_posix() for c in carpetas]
    opciones = ("--cached", "--others", "--exclude-standard", "--", "task_config.yaml", *rutas)
    datos = entrega._git(root, "ls-files", "-v", "-z", "--with-tree=HEAD", *opciones)
    visibles = set()
    configurada = False
    for registro in datos.decode("utf-8", "surrogateescape").split("\0"):
        if not registro:
            continue
        marca, ruta = registro[0], registro[2:]
        path = root / ruta
        if ruta != "task_config.yaml" and (path.parent not in carpetas or path.suffix.lower() != ".md"):
            continue
        if marca not in ("H", "?") or (ruta == "task_config.yaml" and not path.is_file()):
            raise ValueError(f"Inventario parcial: {ruta} ausente u oculto en Git. Revisa la copia principal.")
        if ruta == "task_config.yaml":
            configurada = marca == "H"
        else:
            visibles.add(path)
    # Una carpeta puede seguir visible aunque la otra haya vuelto a su ruta por defecto.
    if configurada:
        anterior = load_yaml(entrega._git(root, "show", "HEAD:task_config.yaml").decode("utf-8")) or {}
        if set(carpetas_maestras(root, anterior)) != set(carpetas):
            raise ValueError("Han cambiado las carpetas del inventario. Revisa task_config.yaml antes de continuar.")
    return visibles


def fichas(root, carpetas, leer=frontmatter):
    """Lee cada cabecera una vez. No confundir una copia incompleta con un plan vacío."""
    raiz = root.resolve()
    for carpeta in carpetas:
        real = carpeta.resolve()
        if not real.is_relative_to(raiz) or real != raiz / carpeta.relative_to(root):
            raise ValueError(f"Carpeta de fichas fuera del proyecto o enlazada: {carpeta}")
    visibles = _visibles(root, carpetas) if (root / ".git").exists() else None
    maestras = {}
    hijas = {}
    for carpeta in carpetas:
        for path in sorted(carpeta.glob("*.md")):
            oculta = visibles is not None and path not in visibles
            if visibles is not None:
                visibles.discard(path)
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Ficha no regular o enlazada: {path.name}")
            try:
                fm = leer(path)
            except Exception as error:
                raise ValueError(f"No se pudo leer la ficha {path.name}: {error}") from error
            iid = str(fm.get("id") or "").strip() if isinstance(fm, dict) else ""
            if not iid:
                if path.name.startswith(("T-", "B-")):
                    raise ValueError(f"Ficha sin identificador válido: {path.name}")
                continue
            if path.name.startswith(("T-", "B-")) and not path.name.startswith((iid + "-", iid + ".")):
                raise ValueError(f"El identificador {iid} no coincide con {path.name}.")
            if oculta:
                raise ValueError(f"Ficha oculta a Git: {path.name}")
            if iid in maestras or iid in hijas:
                raise ValueError(f"Ficha duplicada en el inventario: {iid}")
            asignada = fm.get("version") or fm.get("status") in ("in_progress", "planned", "blocked")
            if asignada and not clave_version(fm.get("version")):
                raise ValueError(f"La ficha {iid} no tiene una versión válida.")
            if fm.get("parent_id"):
                hijas[iid] = fm["parent_id"]
            else:
                maestras[iid] = (path, fm)
    if visibles:
        raise ValueError(
            f"Inventario parcial: falta {min(visibles).relative_to(root).as_posix()} en la copia principal."
        )
    for iid, padre in hijas.items():
        if padre not in maestras:
            raise ValueError(f"Inventario parcial: falta la ficha maestra {padre} de {iid}.")
    return maestras


def comprobar_trabajo(root, iid="", version=None, *, cambios_locales=False):
    comprobar_principal(root)
    cfg = configuracion(root)
    rama = entrega._git(root, "branch", "--show-current").decode().strip()
    activa = comprobar_rama(rama, cfg, version)
    inventario = fichas(root, carpetas_maestras(root, cfg))
    if iid:
        comprobar_ficha(iid, inventario.get(iid, (None, None))[1], activa)
    if cambios_locales:
        cambios = entrega.cambios(root)
        for identificador, (path, fm) in inventario.items():
            if path.relative_to(root).as_posix() in cambios and fm.get("version"):
                comprobar_ficha(identificador, fm, activa)
    return rama
