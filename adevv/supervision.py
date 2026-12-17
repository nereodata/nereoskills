"""Señales de progreso y decisiones de recuperación comunes a los arneses."""

import hashlib
import json
import re

from adevv.revisiones import huella_producto, pide_humano

INTERVALO_S = 15 * 60


def huella(root, iid="", informes=()):
    # No se atribuye progreso a logs, métricas, commits vacíos ni notas de diagnóstico.
    try:
        producto = huella_producto(root)
        identificador_valido = iid and re.fullmatch(r"[\w.-]+", iid)
        if not identificador_valido and not informes:
            return producto
        # Hades puede dedicar todo el turno a su informe, excluido de la huella de producto.
        revision = root / "docs" / "review"
        if identificador_valido:
            informes = (
                revision / "code_reviews" / f"{iid}-code-review.md",
                revision / "versions" / f"{iid}-arquitectura.md",
                *informes,
            )
        return (
            producto,
            *(
                hashlib.sha256(p.read_bytes()).digest()
                if p.is_file() and p.resolve().is_relative_to(root.resolve())
                else None
                for p in dict.fromkeys(informes)
            ),
        )
    except (OSError, ValueError):
        # Un fichero puede desaparecer o estar a medio escribir durante la lectura.
        return None


def sesion_valida(valor):
    return valor if isinstance(valor, str) and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9._:-]{0,255}", valor) else None


def motivo_humano(codigo, texto):
    texto = texto or ""
    if pide_humano(texto):
        return next(linea.strip() for linea in texto.splitlines() if pide_humano(linea))[:500]
    if codigo:
        for linea in reversed(texto.splitlines()):
            if re.search(
                r"\b(?:401|403|unauthorized|forbidden|permission denied|access denied|acceso denegado|"
                r"authentication (?:failed|required)|invalid (?:api key|token)|invalid_api_key|login required|"
                r"not logged in|please (?:log|sign) in|approval required|requires human (?:input|approval)|"
                r"intervención humana (?:necesaria|requerida)|(?:requiere|necesito) intervención humana|"
                r"read-only file system|token (?:caducado|inválido))\b",
                linea,
                re.I,
            ):
                return linea.strip()[:500]
    return ""


def sesion_perdida(texto):
    return any(
        t in texto.lower()
        for t in (
            "error al reanudar",
            "session not found",
            "no conversation found",
            "invalid session",
            "no rollout found",
        )
    )


def limite(config, cli=None):
    try:
        return max(0, int(cli if cli is not None else config.get("reintentos_arnes", 3)))
    except (ValueError, TypeError, OverflowError):
        return 3


class Recuperacion:
    """Presupuesto por paso. Una causa ya vista en el mismo estado no se vuelve a intentar."""

    def __init__(self, tope):
        self.tope = tope
        self.fallos = set()

    def decidir(self, codigo, datos, texto, estado):
        if datos.get("intervencion") or datos.get("acceso_denegado") or codigo in (126, 127):
            return "intervencion", "parar"
        if codigo == 124:
            causa = (
                "sin_progreso"
                if datos.get("sin_progreso")
                else "inactividad"
                if datos.get("inactividad")
                else "timeout"
            )
            firma = causa
        else:
            causa = "fallo_tecnico"
            error = re.search(r"\b5\d\d\b", texto)
            firma = error[0] if error else re.sub(r"\s+", " ", texto.lower().strip())[-500:]
            firma = re.sub(r"\b[0-9a-f-]{8,}\b|\d+", "#", firma) if not error else firma
        clave = (codigo, firma, estado)
        if clave in self.fallos:
            return "fallo_repetido", "parar"
        if len(self.fallos) >= self.tope:
            return "reintentos_agotados", "parar"
        self.fallos.add(clave)
        return causa, "reintentar"


class Progreso:
    """Distingue operaciones nuevas de latidos, IDs, contadores y mensajes repetidos."""

    def __init__(self, leer_huella):
        self.leer_huella = leer_huella
        self.estados = {leer_huella()}
        self.operaciones = set()
        self.anteriores = 0
        self.intervencion = ""

    def observar(self, evento):
        tipo = evento.get("type")
        item = evento.get("item")
        if tipo == "item.completed" and isinstance(item, dict):
            if item.get("status") == "failed" or item.get("exit_code"):
                return
            clase = item.get("type")
            if clase == "agent_message":
                self._mensaje(item.get("text"))
            if clase in ("command_execution", "file_change", "mcp_tool_call", "web_search", "todo_list"):
                self._anotar(
                    clase,
                    {k: item[k] for k in ("command", "changes", "tool", "arguments", "query", "items") if k in item},
                )
        elif tipo == "assistant" and isinstance(evento.get("message"), dict):
            bloques = evento["message"].get("content")
            for bloque in bloques if isinstance(bloques, list) else ():
                if isinstance(bloque, dict) and bloque.get("type") == "tool_use":
                    self._anotar(bloque.get("name"), bloque.get("input"))
                if isinstance(bloque, dict) and bloque.get("type") == "text":
                    self._mensaje(bloque.get("text"))
        elif evento.get("event") == "step_update":
            paso = evento.get("step_update")
            if isinstance(paso, dict) and not paso.get("error"):
                self._anotar(paso.get("type"), {k: paso[k] for k in ("command", "tool", "input", "path") if k in paso})
                self._mensaje(paso.get("response"))

    def _mensaje(self, texto):
        if isinstance(texto, str) and texto.strip():
            self.intervencion = motivo_humano(0, texto)
            self._anotar("mensaje", re.sub(r"\d+", "#", texto.strip()))

    def _anotar(self, clase, datos):
        if datos:
            contenido = json.dumps([clase, datos], sort_keys=True).encode()
            self.operaciones.add(hashlib.sha256(contenido).digest())

    def evaluar(self):
        actual = self.leer_huella()
        cambios = actual is not None and actual not in self.estados
        self.estados.add(actual)
        cantidad = len(self.operaciones)
        nuevas = cantidad - self.anteriores
        self.anteriores = cantidad
        return {"progreso": cambios or bool(nuevas), "cambios": cambios, "operaciones_nuevas": nuevas}
