"""Identidad de versiones, huella de producto, evidencias y validación de revisiones."""

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from adevv import entrega, inventario
from adevv.inventario import carpetas_maestras, clave_version, nombre_version as nombre_version
from adevv.registro_metricas import bloqueo, leer_registros
from adevv.yaml_lite import load_yaml

EVIDENCIAS = "orquestar_evidencias.jsonl"


def _es_ignorado_huella(rel: str) -> bool:
    partes = rel.split("/")
    if ".git" in partes or "__pycache__" in partes or any(p.startswith(".adevv-") for p in partes):
        return True
    if len(partes) == 1 and (rel.startswith(("orquestar.", "orquestar_", "telegram.")) or rel == ".env"):
        return True
    return False


def _rutas_excluidas(root, carpetas=None):
    root = Path(root)
    carpetas = carpetas if carpetas is not None else carpetas_maestras(root)
    excl = []
    for p in carpetas:
        try:
            excl.append(p.resolve().relative_to(root.resolve()).as_posix().rstrip("/") + "/")
        except ValueError:
            pass
    excl.append("docs/review/")
    return tuple(excl)


def _git_env():
    return {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GCM_INTERACTIVE": "never",
    }


def huella_producto(root, arbol=None, carpetas=None):
    """SHA-256 determinista del código/archivos de producto excluyendo plan, revisiones y estado efímero."""
    root = Path(root).resolve()
    excluidos = _rutas_excluidas(root, carpetas)
    digest = hashlib.sha256()
    tiene_git = (root / ".git").exists()
    if arbol and tiene_git:
        try:
            entradas = subprocess.check_output(
                ["git", "ls-tree", "-rz", "--name-only", "--full-tree", arbol],
                cwd=root,
                env=_git_env(),
                stderr=subprocess.DEVNULL,
            )
            rutas = sorted({x.decode("utf-8", errors="replace") for x in entradas.split(b"\0") if x})
            for rel in rutas:
                if rel.startswith(excluidos) or _es_ignorado_huella(rel):
                    continue
                contenido = subprocess.check_output(
                    ["git", "show", f"{arbol}:{rel}"], cwd=root, env=_git_env(), stderr=subprocess.DEVNULL
                )
                digest.update(rel.encode("utf-8") + b"\0")
                digest.update(hashlib.sha256(contenido).digest() + b"\0")
            return digest.hexdigest()
        except (OSError, subprocess.CalledProcessError):
            pass

    candidatos = None
    if tiene_git:
        try:
            salida = subprocess.check_output(
                ["git", "ls-files", "-co", "--exclude-standard", "-z"],
                cwd=root,
                env=_git_env(),
                stderr=subprocess.DEVNULL,
            )
            if isinstance(salida, bytes):
                candidatos = [x.decode("utf-8", errors="replace") for x in salida.split(b"\0") if x]
        except (OSError, subprocess.CalledProcessError):
            candidatos = None
    if candidatos is None:
        candidatos = [
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(root).parts
        ]

    for rel in sorted(set(candidatos)):
        if rel.startswith(excluidos) or _es_ignorado_huella(rel):
            continue
        fp = root / rel
        if fp.is_file():
            digest.update(rel.encode("utf-8") + b"\0")
            digest.update(hashlib.sha256(fp.read_bytes()).digest() + b"\0")
    return digest.hexdigest()


def declaracion(texto):
    """Extrae (veredicto, huella) de las líneas propias del informe (ignorando cercos de código y citas)."""
    en_cerco = False
    veredicto = ""
    huella = None
    for cruda in (texto or "").splitlines()[:40]:
        linea = cruda.strip()
        if linea.startswith(("```", "~~~")):
            en_cerco = not en_cerco
            continue
        if en_cerco or linea.startswith(">"):
            continue
        if not veredicto:
            m = re.search(
                r"(?:^|[#*\-\s])veredicto\**\s*:\s*[^A-Za-z0-9N/]*(APROBADO|RECHAZADO|N/A)\b",
                linea,
                re.I,
            ) or re.match(r"^\**\s*(APROBADO|RECHAZADO|N/A)\s*\**$", linea, re.I)
            if m:
                veredicto = m.group(1).upper()
                continue
        if huella is None:
            mh = re.match(r"Producto revisado:\s*([0-9a-fA-F]{12,64})\b", linea)
            if mh:
                huella = mh.group(1).lower()
    return veredicto, huella


def pide_humano(texto):
    """Indica si un informe de revisión solicita explícitamente intervención humana (`para: humano`)."""
    en_cerco = False
    for cruda in (texto or "").splitlines():
        linea = cruda.strip()
        if linea.startswith(("```", "~~~")):
            en_cerco = not en_cerco
            continue
        if en_cerco or linea.startswith(">"):
            continue
        if re.search(r"(?:^|[\s(\[*`])(?:para|pendiente_de)\**\s*:\s*\**\s*`?humano`?\b", linea, re.I):
            return True
    return False


_SEVERIDAD_ICONOS = {"🔴": "critico", "🟠": "alta", "🟡": "media", "🔵": "baja"}


def _clasificar_hallazgo(titulo: str, cuerpo: str, severidad: str = "") -> dict:
    bloque = f"{titulo}\n{cuerpo}"
    sev = severidad
    if not sev:
        for icono, nombre in _SEVERIDAD_ICONOS.items():
            if icono in bloque:
                sev = nombre
                break
    m_dest = re.search(
        r"(?:^|[\s(\[*`·])destino\**\s*:\s*\**\s*`?(resolver|registrar|descartar)`?\b", bloque, re.I | re.M
    )
    destino = m_dest.group(1).lower() if m_dest else ""
    m_para = re.search(
        r"(?:^|[\s(\[*`·])(?:para|pendiente_de)\**\s*:\s*\**\s*`?(desarrollador|especificador|humano)`?\b",
        bloque,
        re.I | re.M,
    )
    para = m_para.group(1).lower() if m_para else ""
    if destino == "registrar":
        accion = "registrar"
    elif destino == "descartar":
        accion = "descartar"
    elif para == "humano":
        accion = "humano"
    else:
        accion = "resolver"
    titulo_limpio = re.sub(r"^[🔴🟠🟡🔵\s]+", "", titulo).strip()
    m_cod = re.match(r"^(H-\d+)\s*[·:\-—]\s*(.+)$", titulo_limpio)
    codigo = m_cod.group(1) if m_cod else ""
    if m_cod:
        titulo_limpio = m_cod.group(2).strip()
    return {
        "codigo": codigo,
        "titulo": titulo_limpio or titulo.strip(),
        "severidad": sev,
        "para": para,
        "destino": destino,
        "accion": accion,
        "detalle": cuerpo.strip(),
    }


def extraer_hallazgos_version(texto: str) -> list[dict]:
    """Extrae hallazgos estructurados (encabezados H-XX o viñetas con severidad/destino) de un informe."""
    hallazgos: list[dict] = []
    en_cerco = False
    actual_titulo = ""
    actual_lineas: list[str] = []
    tiene_bloques = False

    def _cerrar_bloque() -> None:
        nonlocal actual_titulo, actual_lineas
        if actual_titulo:
            hallazgos.append(_clasificar_hallazgo(actual_titulo, "\n".join(actual_lineas)))
        actual_titulo = ""
        actual_lineas = []

    for cruda in (texto or "").splitlines():
        linea = cruda.strip()
        if linea.startswith(("```", "~~~")):
            en_cerco = not en_cerco
            if actual_titulo:
                actual_lineas.append(cruda)
            continue
        if en_cerco:
            if actual_titulo:
                actual_lineas.append(cruda)
            continue
        m_head = re.match(r"^#{2,4}\s+(.+)$", linea)
        if m_head:
            cab = m_head.group(1).strip()
            if re.match(r"^(?:[🔴🟠🟡🔵]\s*)?H-\d+\b", cab) or any(ic in cab for ic in _SEVERIDAD_ICONOS):
                _cerrar_bloque()
                actual_titulo = cab
                tiene_bloques = True
                continue
            _cerrar_bloque()
            continue
        if linea == "---":
            _cerrar_bloque()
            continue
        if actual_titulo:
            actual_lineas.append(cruda)

    _cerrar_bloque()
    if tiene_bloques:
        return hallazgos

    en_cerco = False
    for cruda in (texto or "").splitlines():
        linea = cruda.strip()
        if linea.startswith(("```", "~~~")):
            en_cerco = not en_cerco
            continue
        if en_cerco or linea.startswith(">"):
            continue
        if re.match(r"^[-*]\s+", linea) and (
            any(ic in linea for ic in _SEVERIDAD_ICONOS) or re.search(r"\b(?:destino|para)\s*:", linea, re.I)
        ):
            cuerpo = re.sub(r"^[-*]\s+", "", linea)
            titulo = re.sub(r"\([^)]*\)\s*:?\s*", "", cuerpo).strip()
            titulo = re.sub(r"^\*+|\*+$", "", titulo).strip()
            hallazgos.append(_clasificar_hallazgo(titulo or cuerpo, cuerpo))
    return hallazgos


def _ficha_declarada(texto):
    for linea in texto.splitlines()[:6]:
        if m := re.fullmatch(r"Ficha:\s*([TB]-[A-Z0-9-]+-\d+)\s*", linea):
            return m[1]
    return None


def _motivo_alcance_arquitectura(texto, veredicto):
    if re.search(r"^\s*(?:\*\*)?Ficha(?:\*\*)?:", "\n".join(texto.splitlines()[:40]), re.I | re.M):
        return "informe individual, no transversal"
    if veredicto == "N/A":
        return "N/A no admite revisión transversal"
    return ""


def motivo_informe(path, *, iid=None, arquitectura=False):
    """Valida el veredicto formal de un informe de revisión."""
    try:
        texto = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return "informe ausente"
    except (OSError, UnicodeError):
        return "informe ilegible"
    if iid and (otra := _ficha_declarada(texto)) and otra != iid:
        return f"el informe corresponde a {otra}"
    veredicto, _ = declaracion(texto)
    if arquitectura and (motivo := _motivo_alcance_arquitectura(texto, veredicto)):
        return motivo
    if veredicto == "APROBADO":
        return ""
    if veredicto == "RECHAZADO":
        return "informe rechazado"
    if veredicto == "N/A":
        if re.search(
            r"Motivo:\s*.*(?:sin cambios de c[oó]digo|sin c[oó]digo|no hay cambios de c[oó]digo|fuera de superficies cr[ií]ticas|sin superficies cr[ií]ticas)",
            texto,
            re.I,
        ):
            return ""
        return "N/A sin justificación de ausencia de código"
    return "informe sin veredicto formal"


def archivar_informe(root: Path, informe: Path, contenido: bytes | None, *, avance=False) -> list[Path]:
    """Conserva una ronda anterior o de avance al margen del dictamen que lee el selector."""
    if contenido is None:
        return []
    fecha = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    sufijo = "avance-" if avance else ""
    copia = informe.parent / "historial" / f"{informe.stem}-{sufijo}{fecha}.md"
    entrega.comprobar_ruta(root, copia)
    copia.parent.mkdir(parents=True, exist_ok=True)
    with copia.open("xb") as archivo:
        archivo.write(contenido)
    return [copia]


def sellar_informe(root, informe, iid, anterior, *, ronda=None, commit=None, arquitectura=False):
    """Sella el producto observado, también si la revisión individual aún no tiene commit."""
    texto = informe.read_text(encoding="utf-8")
    veredicto, _ = declaracion(texto)
    if not veredicto or (arquitectura and _motivo_alcance_arquitectura(texto, veredicto)):
        return "", []
    if iid and (otra := _ficha_declarada(texto)) and otra != iid:
        raise entrega.EntregaError(f"{iid}: el informe corresponde a {otra}. Comprueba la ruta del dictamen.")
    historico = archivar_informe(root, informe, anterior)
    lineas = texto.splitlines()
    sellos = [f"Producto revisado: {huella_producto(root)}", f"Fecha: {datetime.now().astimezone().isoformat()}"]
    if iid:
        sellos.append(f"Ficha: {iid}")
    if commit:
        sellos.append(f"Commit revisado: {commit}")
    if ronda:
        sellos.append(f"Reparación de suite: {ronda}")
    while len(lineas) > 1 and lineas[1].startswith(
        ("Producto revisado:", "Fecha:", "Ficha:", "Commit revisado:", "Reparación de suite:")
    ):
        lineas.pop(1)
    lineas[1:1] = sellos
    informe.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return veredicto, historico


def motivo_revision(root, iid, ficha=None, carpetas=None, *, datos=None):
    """Devuelve '' si la revisión del ítem está aprobada o exenta por no tocar superficies críticas."""
    root = Path(root)
    informe = root / "docs" / "review" / "code_reviews" / f"{iid}-code-review.md"
    motivo = motivo_informe(informe, iid=iid)
    if motivo == "informe rechazado":
        # Un evaluador independiente puede cerrar el ciclo sin borrar el dictamen de Hades.
        evaluacion = informe.with_name(f"{iid}-replanteamiento.md")
        if evaluacion.is_file() and declaracion(evaluacion.read_text(encoding="utf-8"))[0] == "APROBADO":
            sello = "Dictamen Hades: " + hashlib.sha256(informe.read_text(encoding="utf-8").encode()).hexdigest()
            if sello in evaluacion.read_text(encoding="utf-8").splitlines()[:4]:
                motivo, informe = "", evaluacion
    if not motivo and ficha:
        if datos is None:
            datos = inventario.frontmatter(Path(ficha)) if Path(ficha).is_file() else {}
        ronda = datos.get("suite_ronda")
        if ronda and not revisa_reparacion(informe, ronda):
            return "falta revisar la última reparación de la suite"
    return motivo


def revisa_reparacion(informe, ronda):
    """Solo un nuevo fallo real de cierre abre otra ronda de reparación."""
    return f"Reparación de suite: {ronda}" in informe.read_text(encoding="utf-8").splitlines()[:6]


def ultima_reparacion(items, version):
    """Última ronda de reparación completada que debe cubrir la revisión transversal."""
    vk = clave_version(version)
    return max(
        (
            i["suite_ronda"]
            for i in items
            if i.get("suite_ronda")
            and str(i.get("status")).strip().lower() == "completed"
            and clave_version(i.get("version")) == vk
        ),
        default=None,
    )


def motivo_arquitectura(informe, items, version):
    """Aplica el mismo criterio al seleccionar el siguiente paso y al publicar."""
    if motivo := motivo_informe(informe, arquitectura=True):
        return motivo
    ronda = ultima_reparacion(items, version)
    if ronda and not revisa_reparacion(informe, ronda):
        return "falta revisar la última reparación de la suite"
    return ""


def diagnostico_revision(root, iid, ficha=None, carpetas=None):
    """Describe el bloqueo de revisión añadiendo causa de cuota si Hades quedó sin cuota."""
    motivo = motivo_revision(root, iid, ficha, carpetas)
    if not motivo:
        return ""
    ultimo = None
    for dato in leer_registros(root, tolerar_ultima=True):
        if dato.get("tipo") == "agente" and dato.get("rol") == "hades" and dato.get("id") == iid:
            ultimo = dato
    if ultimo and (ultimo.get("sin_cuota") or ultimo.get("cuota_espera_s")):
        motivo += "; Hades sin cuota: recuperar disponibilidad de Hades"
    accion = "Corrige los hallazgos. " if motivo.startswith("informe rechazado") else ""
    if motivo.startswith("el informe corresponde"):
        accion = "Conserva ambos trabajos y comprueba la ruta del dictamen. "
    return f"{iid}: {motivo}. {accion}Reanuda revisar-tarea con adevv orquestar y vuelve a validar el cierre."


def pendientes_cierre(root, version, cfg=None, *, apertura=False, arquitectura=False):
    """Comprueba fichas pendientes y, para publicar, el dictamen transversal de la versión."""
    root = Path(root)
    limite = clave_version(version)
    if not limite:
        return [f"Versión inválida: {version}"]
    carpetas = carpetas_maestras(root, cfg)
    try:
        fichas = inventario.fichas(root, carpetas)
    except (ValueError, OSError, entrega.EntregaError) as error:
        return [str(error)]
    pendientes = []
    for iid, (path, fm) in fichas.items():
        vk = clave_version(fm.get("version"))
        if not vk or vk > limite or (apertura and vk == limite):
            continue
        status = str(fm.get("status", "")).strip().lower()
        if status not in inventario.CERRADO:
            pendientes.append(f"{iid}: trabajo pendiente en {nombre_version(vk)} ({status or 'sin estado'}).")
        elif vk == limite and status == "completed":
            mensaje = diagnostico_revision(root, iid, path, carpetas)
            if mensaje:
                pendientes.append(mensaje)
    if arquitectura:
        informe = root / f"docs/review/versions/{nombre_version(limite)}-arquitectura.md"
        motivo = motivo_arquitectura(informe, (fm for _, fm in fichas.values()), version)
        if motivo:
            pendientes.append(f"La revisión de arquitectura no está aprobada ({motivo}). Reanuda adevv orquestar.")
    return pendientes


def evidencia_vigente(root: Path, huella: str, comando: str) -> bool:
    """Comprueba si comando ya pasó en verde para la misma huella de producto."""
    archivo = Path(root) / EVIDENCIAS
    if not archivo.is_file():
        return False
    cmd_norm = " ".join(comando.strip().split())
    exito = False
    for linea in archivo.read_text(encoding="utf-8", errors="replace").splitlines():
        if not linea.strip():
            continue
        try:
            d = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if d.get("huella") == huella and " ".join(str(d.get("comando", "")).strip().split()) == cmd_norm:
            exito = d.get("codigo") == 0
    return exito


def registrar_evidencia(root: Path, huella: str, comando: str, codigo: int, duracion_s: int = 0) -> None:
    """Persiste el resultado de una verificación vinculada a su huella de producto."""
    root = Path(root)
    fila = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "huella": huella,
        "comando": " ".join(comando.strip().split()),
        "codigo": int(codigo),
        "duracion_s": int(duracion_s),
    }
    with bloqueo(root):
        with (root / EVIDENCIAS).open("a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def verificar_restriccion_release(root: Path, actor: str, accion: str, cfg: dict | None = None) -> None:
    """Valida políticas opcionales task_config.yaml::release.restricciones."""
    if cfg is None:
        p = Path(root) / "task_config.yaml"
        cfg = (load_yaml(p) or {}) if p.is_file() else {}
    restricciones = ((cfg.get("release") or {}).get("restricciones") or {}).get(accion)
    if isinstance(restricciones, dict) and restricciones.get("permitido") is False:
        raise ValueError(f"Acción de release '{accion}' deshabilitada por configuración.")
    if isinstance(restricciones, list) and actor not in restricciones:
        raise ValueError(f"El actor '{actor}' no está autorizado para '{accion}'.")


def ejecutar_preflight_worktree(
    root: Path, worktree: Path, command: str, ejecutar_fn, timeout: float = 600, *, guardar_evidencia: bool = True
) -> None:
    """Ejecuta un comando de preflight salvo que su huella de producto ya esté acreditada en verde."""
    huella = huella_producto(worktree)
    if evidencia_vigente(root, huella, command):
        return
    ejecutar_fn(worktree, command, shell=True, timeout=timeout)
    if guardar_evidencia:
        registrar_evidencia(root, huella, command, 0)
