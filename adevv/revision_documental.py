"""Revisión del impacto de una versión sobre la documentación de uso."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

from adevv.revisiones import clave_version, huella_producto, nombre_version

_FORMATOS = {".md", ".mdx", ".rst", ".adoc", ".txt"}
_CARPETAS_INTERNAS = {"plan", "review", "design", "requirements", "features"}
_FICHAS_INTERNAS = {"requirements", "req_analysis", "platform_plan", "platform_review", "work_plan"}
_NOMBRES = re.compile(r"^(readme|manual|gu[ií]a|guide|tutorial|quickstart|user[-_ ]guide)(?:[._ -]|$)", re.I)


def _git(root, *args, entrada=None):
    return subprocess.check_output(
        ["git", *args],
        cwd=root,
        input=entrada,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        timeout=30,
    ).decode("utf-8", errors="replace")


def _es_guia(ruta):
    partes = PurePosixPath(ruta).parts
    nombre = PurePosixPath(ruta)
    if not partes or nombre.suffix.lower() not in _FORMATOS:
        return False
    if partes[0].lower() == "docs":
        return not (_CARPETAS_INTERNAS.intersection(partes[1:-1]) or nombre.stem in _FICHAS_INTERNAS)
    if any(
        p.lower() in {"manual", "manuales", "manuals", "tutorial", "tutoriales", "tutorials", "guides", "guias"}
        for p in partes[:-1]
    ):
        return not _CARPETAS_INTERNAS.intersection(partes[:-1])
    return len(partes) == 1 and bool(_NOMBRES.match(nombre.stem))


@dataclass(frozen=True)
class RevisionDocumental:
    root: Path
    version: str
    base: str
    huella: str
    archivos: tuple[str, ...]

    @property
    def ruta(self):
        return self.root / "docs" / "review" / "versions" / f"{self.version}-documentacion.json"

    def _validar(self, datos):
        if not isinstance(datos, dict):
            raise ValueError("El informe documental debe ser un objeto JSON.")
        if not isinstance(datos.get("alcance"), str) or not datos["alcance"].strip():
            raise ValueError("El informe debe indicar qué impacto documental se comprobó.")
        revisados = datos.get("revisados")
        if (
            not isinstance(revisados, list)
            or not revisados
            or not all(isinstance(p, str) and p in self.archivos for p in revisados)
        ):
            raise ValueError("El informe debe identificar la documentación de uso examinada.")
        correcciones = datos.get("correcciones")
        if not isinstance(correcciones, list) or not all(
            isinstance(c, dict)
            and all(isinstance(c.get(k), str) and c[k].strip() for k in ("documento", "motivo", "resultado"))
            and c["documento"] in revisados
            for c in correcciones
        ):
            raise ValueError(
                "Cada corrección debe identificar un documento revisado, su motivo y el resultado esperado."
            )
        archivos = [c["documento"] for c in correcciones]
        if len(archivos) != len(set(archivos)):
            raise ValueError("Agrupa las correcciones de un mismo documento.")
        return datos

    def sellar(self, texto):
        datos = self._validar(json.loads(texto))
        return {
            "version": self.version,
            "base": self.base,
            "huella": self.huella,
            "alcance": datos["alcance"],
            "revisados": datos["revisados"],
            "correcciones": datos["correcciones"],
        }

    def vigente(self):
        try:
            if self.ruta.resolve() != self.ruta:
                return None
            datos = self._validar(json.loads(self.ruta.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return None
        if (datos.get("version"), datos.get("base"), datos.get("huella")) != (self.version, self.base, self.huella):
            return None
        return datos

    def resumen_cambios(self):
        return _git(self.root, "diff", "--no-ext-diff", self.base, "HEAD")


def consultar(root, version):
    root = Path(root).resolve()
    objetivo = clave_version(version)
    if not objetivo or not (root / ".git").exists():
        return None
    archivos = {
        p
        for p in _git(root, "ls-files", "-z", "--cached").split("\0")
        if p and _es_guia(p) and (root / p).is_file() and (root / p).resolve().is_relative_to(root)
    }
    etiquetas = _git(root, "for-each-ref", "--merged=HEAD", "--format=%(refname:short) %(objecttype)", "refs/tags")
    anteriores = []
    for linea in etiquetas.splitlines():
        etiqueta, _, tipo = linea.partition(" ")
        vk = clave_version(etiqueta)
        if tipo == "tag" and etiqueta.startswith("v") and vk and vk < objetivo:
            anteriores.append((vk, etiqueta))
    if anteriores:
        base = _git(root, "rev-parse", max(anteriores)[1] + "^{}").strip()
        archivos.update(
            p for p in _git(root, "ls-tree", "-r", "--name-only", "-z", base).split("\0") if p and _es_guia(p)
        )
    else:
        base = _git(root, "hash-object", "-t", "tree", "--stdin", entrada=b"").strip() if archivos else ""
    if not archivos:
        return None
    return RevisionDocumental(root, nombre_version(objetivo), base, huella_producto(root), tuple(sorted(archivos)))


def motivo_bloqueo(root, version):
    revision = consultar(root, version)
    if revision is None:
        return ""
    informe = revision.vigente()
    if informe is None:
        return f"Falta una revisión documental vigente de {version}. Ejecuta adevv orquestar en la rama de la versión."
    if informe["correcciones"]:
        return f"La revisión documental de {version} tiene correcciones. Ejecuta adevv orquestar para resolverlas."
    return ""


def clave_correccion(version, correccion):
    datos = (version, correccion["documento"])
    return hashlib.sha256(json.dumps(datos, ensure_ascii=False).encode("utf-8")).hexdigest()
