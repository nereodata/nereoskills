"""Altas Issue-as-Code y comprobaciones del backlog entre worktrees."""

import os
import re
import subprocess
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import quote

from adevv.registro_metricas import bloqueo_archivo
from adevv.revisiones import carpetas_maestras, clave_version
from adevv.yaml_lite import load_yaml


class AltaError(RuntimeError):
    """Git o el proyecto impiden confirmar el alta."""


@dataclass(frozen=True)
class Alta:
    id: str
    rama: str
    hash: str
    ficha: Path

    def __str__(self):
        return f"{self.id} · {self.rama} · {self.hash}"


def _git(root, *args, ausente=()):
    comando = args[1] if args[0] == "--literal-pathspecs" else args[0]
    try:
        proceso = subprocess.run(
            ["git", "-C", str(root), *args],
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
            capture_output=True,
            encoding="utf-8",
            errors="surrogateescape",
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise AltaError(f"git {comando}: {error}") from error
    if proceso.returncode in ausente:
        return ""
    if proceso.returncode:
        raise AltaError(f"git {comando}: {proceso.stderr.strip() or proceso.stdout.strip()}")
    return proceso.stdout


def git_comun(root):
    return Path(_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\r\n"))


def _raiz(path):
    return Path(_git(path, "rev-parse", "--show-toplevel").rstrip("\r\n")).resolve()


def _worktrees(root):
    datos = _git(root, "worktree", "list", "--porcelain", "-z")
    for entrada in datos.split("\0\0"):
        campos = dict(linea.partition(" ")[::2] for linea in entrada.split("\0") if linea)
        if "worktree" in campos and "bare" not in campos:
            yield Path(campos["worktree"]), campos.get("branch", "").removeprefix("refs/heads/"), campos.get("HEAD", "")


def _rutas(salida):
    return {ruta for ruta in salida.split("\0") if ruta}


def _listado(root, *patrones):
    return _rutas(_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *patrones))


def _cfg(root):
    path = root / "task_config.yaml"
    return (load_yaml(path) or {}) if path.is_file() else {}


def _head(root):
    return _git(root, "rev-parse", "--verify", "--quiet", "HEAD", ausente=(1,)).strip()


def _rama(root):
    ref = _git(root, "symbolic-ref", "--quiet", "HEAD", ausente=(1,)).strip()
    if not ref.startswith("refs/heads/"):
        raise AltaError("El alta requiere una rama activa (HEAD está desacoplado).")
    return ref.removeprefix("refs/heads/")


def _cabecera(texto):
    if not texto.startswith("---\n"):
        return "", texto
    cabecera, separador, cuerpo = texto[4:].partition("\n---\n")
    if not separador:
        raise AltaError("El frontmatter de la ficha debe cerrarse con una línea --- seguida de un salto de línea.")
    return cabecera, cuerpo


def _frontmatter(cabecera):
    datos = load_yaml(cabecera) or {}
    if not isinstance(datos, dict):
        raise AltaError("El frontmatter debe contener campos de una ficha.")
    return datos


def _slug(titulo):
    normalizado = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", normalizado).strip("-")[:50].rstrip("-") or "ficha"


@contextmanager
def operacion(path):
    """Serializa la numeración, escritura y commit en todos los worktrees."""
    root = _raiz(path)
    with bloqueo_archivo(git_comun(root) / "adevv-altas.lock"):
        yield _Altas(root, _rama(root))


class _Altas:
    def __init__(self, root, rama):
        self.root = root
        self.rama = rama
        self.cfg = _cfg(root)

    def _prefijo(self, tipo, componente):
        master = (self.cfg.get("levels") or {}).get("master") or {}
        proyecto = (self.cfg.get("project") or {}).get("prefix") or master.get("id_prefix") or self.cfg.get("prefix")
        prefijo = "-".join(part for part in ("B" if tipo == "bug" else "T", str(proyecto or "PRJ"), componente) if part)
        prefijo = prefijo.upper()
        if not re.fullmatch(r"[BT]-[A-Z0-9]+(?:-[A-Z0-9]+)*", prefijo):
            raise AltaError(f"Prefijo de ficha no válido: {prefijo}")
        return prefijo

    def _siguiente(self, prefijo):
        patron = f":(glob,icase)**/{prefijo}-*.md"
        worktrees = list(_worktrees(self.root))
        desvinculados = [head for _, rama, head in worktrees if not rama and head and head.strip("0")]
        rutas = _rutas(
            _git(
                self.root,
                "log",
                "--all",
                "--reflog",
                "--full-history",
                "--diff-merges=first-parent",
                "--format=",
                "--name-only",
                "-z",
                "--no-renames",
                "--diff-filter=A",
                *desvinculados,
                "--",
                patron,
            )
        )
        for ruta, _, _ in worktrees:
            if ruta.is_dir():
                rutas.update(_listado(ruta, patron))
        numero = re.compile(rf"^{re.escape(prefijo)}-(\d+)(?:-|\.md$)", re.I)
        ultimo = max((int(m[1]) for r in rutas if (m := numero.match(r.rsplit("/", 1)[-1]))), default=0)
        return f"{prefijo}-{ultimo + 1:04d}"

    def nueva(
        self,
        tipo,
        borrador,
        *,
        adjuntos=(),
        componente=None,
        carpeta=None,
        solicitud=None,
    ):
        """Crea una ficha desde Markdown y copia sus adjuntos al directorio del ID."""
        if tipo not in ("tarea", "bug") or bool(componente) != bool(carpeta):
            raise AltaError("Indica tarea o bug y, para una ficha hija, indica componente y carpeta.")
        cabecera, cuerpo = _cabecera(borrador)
        datos = _frontmatter(cabecera)
        titulo = str(datos.get("title") or "").strip()
        if not titulo:
            raise AltaError("La ficha debe declarar title en el frontmatter.")
        if componente and not datos.get("parent_id"):
            raise AltaError("Una ficha hija debe declarar parent_id.")
        prefijo = self._prefijo(tipo, componente)
        tasks, bugs = carpetas_maestras(self.root, self.cfg)
        destino = self.root / carpeta if carpeta else (bugs if tipo == "bug" else tasks)
        if solicitud:
            previo = self._alta_previa(solicitud, destino, prefijo)
            if previo:
                return previo
        iid = self._siguiente(prefijo)
        ficha = destino / f"{iid}-{_slug(titulo)}.md"
        version_rama = (
            clave_version(self.rama.partition("/")[2]) if self.rama.startswith(("release/", "hotfix/")) else None
        )
        version = f"v{'.'.join(map(str, version_rama))}" if version_rama else ""
        hoy = date.today().isoformat()
        campos = {
            "type": "bug" if tipo == "bug" else "funcional",
            "weight": 100,
            "dificultad": "media",
            "version": f'"{version}"',
            "status": "planned" if datos.get("version", version) else "backlog",
            "depende_de": "[]",
            "created_at": hoy,
            "updated_at": hoy,
        }
        lineas = [f"id: {iid}", *(l for l in cabecera.splitlines() if l.partition(":")[0].strip() != "id")]
        lineas.extend(f"{clave}: {valor}" for clave, valor in campos.items() if clave not in datos)
        cuerpo = cuerpo.replace("{{ID}}", iid).strip()
        if not cuerpo:
            cuerpo = f"# {iid}: {titulo}"
        archivos = {}
        nombres = set()
        for origen in map(Path, adjuntos):
            if origen.name.casefold() in nombres:
                raise AltaError(f"Nombre de adjunto repetido: {origen.name}")
            nombres.add(origen.name.casefold())
            ruta = Path("assets") / iid / origen.name
            archivos[destino / ruta] = origen.read_bytes()
        if archivos:
            enlaces = "\n".join(f"- [Adjunto]({quote(p.relative_to(destino).as_posix())})" for p in archivos)
            cuerpo += f"\n\n## Adjuntos\n\n{enlaces}"
        archivos[ficha] = ("---\n" + "\n".join(lineas) + f"\n---\n\n{cuerpo}\n").encode("utf-8")
        mensaje = f"docs(plan): [{iid}] {titulo}"
        if solicitud:
            mensaje += f"\n\nAdevv-Solicitud: {solicitud}"
        return Alta(iid, self.rama, self._guardar(archivos, mensaje), ficha)

    def actualizar(self, ficha, iid, texto, mensaje):
        """Persiste la reapertura de una ficha controlada por la suite de cierre."""
        return Alta(iid, self.rama, self._guardar({ficha: texto.encode("utf-8")}, mensaje, actualizar=True), ficha)

    def _alta_previa(self, solicitud, destino, prefijo):
        if not re.fullmatch(r"[a-f\d]{32,64}", solicitud):
            raise AltaError("Identificador de solicitud no válido.")
        if not _head(self.root):
            return None
        commit = _git(
            self.root,
            "log",
            "-1",
            "--format=%H",
            f"--grep=^Adevv-Solicitud: {solicitud}$",
        ).strip()
        if not commit:
            return None
        for ruta in self._cambios(commit):
            ficha = self.root / ruta
            if ficha.parent == destino and ficha.name.startswith(prefijo + "-") and ficha.suffix == ".md":
                cabecera, _ = _cabecera(_git(self.root, "show", f"{commit}:{ruta}"))
                return Alta(str(_frontmatter(cabecera)["id"]), self.rama, commit, ficha)
        raise AltaError(f"No se pudo verificar la ficha de la solicitud {solicitud} en {commit}.")

    def _cambios(self, commit):
        return _rutas(_git(self.root, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", commit))

    def _guardar(self, archivos, mensaje, *, actualizar=False):
        root = self.root
        anterior = _head(root)
        rutas = []
        for ruta in archivos:
            try:
                rel = ruta.resolve().relative_to(root).as_posix()
            except ValueError as error:
                raise AltaError(f"La ruta está fuera del repositorio: {ruta}") from error
            if ruta.absolute() != root / rel or ".git" in Path(rel).parts:
                raise AltaError(f"La ruta debe ser directa y estar dentro del repositorio: {ruta}")
            rutas.append(rel)

        def git_rutas(*args):
            return _git(root, "--literal-pathspecs", *args, "--", *rutas)

        indexadas = _rutas(git_rutas("ls-files", "-z"))
        en_head = _rutas(git_rutas("ls-tree", "-r", "-z", "--name-only", anterior)) if anterior else set()
        if actualizar:
            if indexadas != set(rutas) or git_rutas("status", "--porcelain", "--untracked-files=all"):
                raise AltaError("La ficha a actualizar debe estar en HEAD y sin cambios locales.")
        elif indexadas or en_head or any(p.exists() or p.is_symlink() for p in archivos):
            raise AltaError("Ya existe una ruta del alta en el worktree, el índice o HEAD.")

        escritos = {}
        directorios = []
        try:
            for ruta, contenido in archivos.items():
                for carpeta in reversed(ruta.parents):
                    if not carpeta.exists():
                        carpeta.mkdir()
                        directorios.append(carpeta)
                if actualizar:
                    escritos[ruta] = ruta.read_bytes()
                    ruta.write_bytes(contenido)
                else:
                    with ruta.open("xb") as nuevo:
                        escritos[ruta] = None
                        nuevo.write(contenido)
            if not actualizar:
                git_rutas("add", "--intent-to-add")
            if _rama(root) != self.rama or _head(root) != anterior:
                raise AltaError("La rama o HEAD cambió durante el alta.")
            git_rutas("commit", "--quiet", "--only", "-m", mensaje)
            confirmado = _head(root)
            historial = _git(root, "rev-list", "--parents", "-1", confirmado).split()
            if (
                _rama(root) != self.rama
                or historial != [confirmado, *([anterior] if anterior else [])]
                or self._cambios(confirmado) != set(rutas)
                or git_rutas("status", "--porcelain")
            ):
                raise AltaError("No se pudo verificar el commit del alta en la rama activa.")
            return confirmado
        except (AltaError, OSError) as error:
            if _head(root) == anterior and _rama(root) == self.rama:
                try:
                    for ruta, anterior_bytes in escritos.items():
                        if anterior_bytes is None:
                            ruta.unlink(missing_ok=True)
                        else:
                            ruta.write_bytes(anterior_bytes)
                    for carpeta in reversed(directorios):
                        if not any(carpeta.iterdir()):
                            carpeta.rmdir()
                    if not actualizar and git_rutas("ls-files", "-z"):
                        git_rutas("rm", "--cached", "--force", "--quiet", "--ignore-unmatch")
                except (AltaError, OSError) as limpieza:
                    raise AltaError(f"{error}. No se pudo revertir por completo el alta: {limpieza}") from error
            raise


def avisos_version(path, version):
    """Localiza fichas de la versión cuya alta falta en HEAD."""
    clave = clave_version(version)
    if clave is None:
        raise AltaError(f"Versión no válida: {version}")
    root = _raiz(path)
    head = _head(root)
    patrones = (":(glob,icase)**/T-*.md", ":(glob,icase)**/B-*.md")
    integradas = _rutas(_git(root, "ls-tree", "-r", "-z", "--name-only", head)) if head else set()
    avisos = []
    for worktree, rama, ref in _worktrees(root):
        if worktree.resolve() == root or not worktree.is_dir():
            continue
        try:
            pendientes = _listado(worktree, *patrones) - integradas
        except AltaError as error:
            avisos.append(f"No se pudo inspeccionar {worktree}: {error}")
            continue
        for ruta in sorted(pendientes):
            ficha = worktree / ruta
            if not ficha.is_file() or ficha.is_symlink():
                continue
            try:
                datos = _frontmatter(_cabecera(ficha.read_text(encoding="utf-8-sig"))[0])
            except (ValueError, AltaError):
                continue
            if not datos.get("id") or clave_version(datos.get("version")) != clave:
                continue
            alta = (
                _git(
                    worktree,
                    "--literal-pathspecs",
                    "log",
                    "-1",
                    "--diff-filter=A",
                    "--format=%H",
                    ref,
                    "--",
                    ruta,
                ).strip()
                if ref and ref.strip("0")
                else ""
            )
            if alta and head:
                ancestros = _git(root, "merge-base", "--all", alta, head, ausente=(1,)).splitlines()
                if alta in ancestros:
                    continue
            estado = f"commit {alta}" if alta else "sin commit"
            avisos.append(
                f"Ficha pendiente de integrar: {datos['id']} · {rama or 'HEAD desacoplado'} · {estado} · {ficha}"
            )
    return avisos
