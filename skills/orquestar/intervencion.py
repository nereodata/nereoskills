"""Gestión ligera y atómica de preguntas humanas (orquestar_preguntas.json)."""

from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import tempfile

from adevv import entrega, inventario
from adevv.registro_metricas import bloqueo
from adevv.revisiones import clave_version, nombre_version
from adevv.store import write_json_atomic

ARCHIVO = "orquestar_preguntas.json"


class RegistroError(ValueError):
    """No se puede determinar qué operación corresponde a cada pregunta."""


def _item_id(fila: dict) -> str:
    """Obtiene el ID de ítem con retrocompatibilidad para esquemas previos (`tarea_id`)."""
    return fila.get("item_id") or fila.get("tarea_id") or ""


def _cargar(root: Path) -> list[dict]:
    p = Path(root) / ARCHIVO
    try:
        datos = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        raise RegistroError(f"No se pudo leer {ARCHIVO}. {error}") from error
    if not isinstance(datos, list):
        raise RegistroError(f"Se esperaba una lista de preguntas en {ARCHIVO}.")
    ids = set()
    for numero, fila in enumerate(datos, 1):
        if (
            not isinstance(fila, dict)
            or not all(isinstance(s, str) and s.strip() for s in (fila.get("id"), _item_id(fila), fila.get("pregunta")))
            or fila["id"] in ids
            or fila.get("estado") not in ("pendiente", "respondida", "incorporada")
            # Estado histórico: la respuesta ya se aplicó, no es una pregunta ni una aprobación activa.
            or (
                fila["estado"] == "incorporada"
                and (fila.get("accion") or not isinstance(fila.get("respuesta"), str) or not fila["respuesta"].strip())
            )
            or (fila["estado"] == "pendiente" and fila.get("respuesta"))
            or ("accion" in fila and not isinstance(fila["accion"], str))
            or (fila.get("accion") and fila["estado"] == "respondida" and fila.get("respuesta") not in ("sí", "no"))
        ):
            raise RegistroError(f"Pregunta inválida o repetida en {ARCHIVO}, entrada {numero}.")
        ids.add(fila["id"])
    return datos


def _guardar(root: Path, filas: list[dict]) -> None:
    write_json_atomic(Path(root) / ARCHIVO, filas)


def revision(root: Path, motor, iid: str) -> Path:
    """Ruta del documento de revisión de versión correspondiente al ítem."""
    ficha = motor.fichero_de(root, iid)
    fm = motor.frontmatter(ficha) if ficha else {}
    vk = clave_version(fm.get("version"))
    ver = nombre_version(vk) if vk else "sin-version"
    return Path(root) / "docs" / "review" / "versions" / f"{ver}-revision.md"


def _actualizar_estado_ficha(
    ficha: Path,
    nuevo_status: str,
    pendiente_de: str | None = None,
    nota: str = "",
    dificultad: str | None = None,
    responsable: str = "Adevv",
) -> None:
    m = inventario.partes_ficha(ficha)
    if not m:
        raise RegistroError(f"No se encontró la cabecera de {ficha.name}.")
    excluir = ("status", "pendiente_de", "dificultad") if dificultad else ("status", "pendiente_de")
    patron = re.compile(rf"^({'|'.join(excluir)})\s*:")
    lineas = [l for l in m.group(2).splitlines() if not patron.match(l)]
    lineas.append(f"status: {nuevo_status}")
    if pendiente_de:
        lineas.append(f"pendiente_de: {pendiente_de}")
    if dificultad:
        lineas.append(f"dificultad: {dificultad}")
    cuerpo = m.group(4)
    cambio = f"estado `{nuevo_status}`"
    if dificultad:
        cambio += f", dificultad `{dificultad}`"
    cuerpo = cuerpo.rstrip() + f"\n\n**{responsable}** · {cambio}.\n"
    if nota:
        cuerpo += f"\n{nota.strip()}\n"
    ficha.write_text(m.group(1) + "\n".join(lineas) + m.group(3) + cuerpo, encoding="utf-8")


def _nueva(filas, iid, pregunta, **datos):
    if not iid.strip() or not pregunta.strip():
        raise RegistroError("Indica el identificador y la pregunta antes de registrarla.")
    num = max((int(re.sub(r"\D", "", f.get("id", "0")) or 0) for f in filas), default=0) + 1
    fila = {
        "id": f"Q-{num:04d}",
        "item_id": iid,
        "pregunta": pregunta.strip(),
        "estado": "pendiente",
        "creada_en": datetime.now().isoformat(timespec="seconds"),
        **datos,
    }
    filas.append(fila)
    return fila


def _contestar(fila, respuesta, usuario):
    fila.update(
        estado="respondida",
        respuesta=respuesta,
        respondida_por=str(usuario),
        respondida_en=datetime.now().isoformat(timespec="seconds"),
    )


def _buscar_aprobacion(filas, iid, accion):
    for fila in reversed(filas):
        if _item_id(fila) != iid or fila.get("estado") == "incorporada":
            continue
        anterior = fila.get("accion", "")
        if anterior == accion:
            return fila
        # Otra reasignación aprobada termina el traslado anterior de esta ficha.
        if (
            accion.casefold().startswith("reasignar ")
            and anterior.casefold().startswith("reasignar ")
            and fila.get("respuesta") == "sí"
        ):
            break
    return None


def aprobacion(root, iid, accion, decision=None, usuario="cli", *, renovar=False):
    """Una decisión por operación concreta. No cambia el estado de trabajo de una ficha."""
    if clave_version(iid):
        iid = nombre_version(clave_version(iid))
    accion = accion.strip()
    with bloqueo(root):
        filas = _cargar(root)
        fila = _buscar_aprobacion(filas, iid, accion)
        if fila and (
            (renovar and fila.get("respuesta") == "no") or (decision == "no" and fila.get("respuesta") == "sí")
        ):
            fila = None
        if fila and (not decision or fila.get("estado") == "respondida"):
            return fila, False
        if not fila:
            fila = _nueva(filas, iid, f"Aprobación para {iid} · {accion} (sí/no)", accion=accion)
        if decision:
            _contestar(fila, decision, usuario)
        _guardar(root, filas)
        return fila, not decision


def resultado(fila):
    if fila["estado"] == "pendiente":
        return f"{fila['id']} · {fila['pregunta']}. Usa adevv orquestar --responder {fila['id']} sí|no o /responder {fila['id']} sí|no."
    estado = "aprobada" if fila["respuesta"] == "sí" else "denegada"
    return f"{fila['id']} · {_item_id(fila)} · {fila['accion']}. Excepción {estado}."


def estado_apertura(root, version):
    fila = _buscar_aprobacion(_cargar(root), version, "abrir")
    return resultado(fila) if fila and fila.get("respuesta") != "sí" else ""


def _ficha_activa(root, motor, iid):
    if clave_version(iid):
        return None
    inventario.comprobar_trabajo(root, iid)
    ficha = motor.fichero_de(root, iid)
    if not ficha:
        raise RegistroError(f"No se encontró la ficha {iid}.")
    estado = str(motor.frontmatter(ficha).get("status") or "").strip().lower()
    if estado in inventario.CERRADO:
        raise RegistroError(f"La ficha {iid} está cerrada ({estado}). Una pregunta no puede reabrirla.")
    return ficha


def _guardar_con_ficha(root, filas, ficha, estado, **cambios):
    """Publica la ficha comprobada antes del registro y revierte si falla el segundo guardado."""
    if ficha is None:  # Las preguntas de versión solo tienen registro.
        _guardar(root, filas)
        return
    with tempfile.TemporaryDirectory(dir=ficha.parent) as carpeta:
        nueva = Path(carpeta) / ficha.name
        shutil.copy2(ficha, nueva)
        _actualizar_estado_ficha(nueva, estado, **cambios)
        datos = inventario.frontmatter(nueva)
        if datos.get("status") != estado or datos.get("pendiente_de") != cambios.get("pendiente_de"):
            raise RegistroError(f"No se pudo actualizar {ficha.name} a {estado}.")
        anterior = Path(carpeta) / "original"
        shutil.copy2(ficha, anterior)
        nueva.replace(ficha)
        try:
            _guardar(root, filas)
        except OSError:
            anterior.replace(ficha)
            raise


def solicitar(root: Path, motor, iid: str, pregunta: str, rama: str = "", *, al_bloquear=None) -> str:
    """Registra una pregunta humana pendiente y bloquea la ficha del ítem."""
    root = Path(root)
    with bloqueo(root):
        ficha = _ficha_activa(root, motor, iid)
        filas = _cargar(root)
        for existente in filas:
            if not existente.get("accion") and _item_id(existente) == iid and existente.get("estado") == "pendiente":
                return existente["id"]
        qid = _nueva(filas, iid, pregunta, rama=rama)["id"]
        _guardar_con_ficha(
            root,
            filas,
            ficha,
            "blocked",
            pendiente_de="humano",
            nota=f"### Pregunta pendiente ({qid})\n{pregunta.strip()}",
        )
    if ficha and al_bloquear:
        al_bloquear(ficha, qid)
    return qid


def consulta(root: Path) -> str:
    """Devuelve las preguntas humanas pendientes para CLI y Telegram."""
    pendientes = [f for f in _cargar(Path(root)) if f.get("estado") == "pendiente"]
    if not pendientes:
        return "No hay preguntas humanas pendientes."
    return "\n".join(f"- *{f['id']}* ({_item_id(f)}): {f['pregunta']}" for f in pendientes)


def pendiente_para(root: Path, iid: str) -> dict | None:
    """Devuelve la primera pregunta humana pendiente para un ítem o versión, si existe."""
    for f in _cargar(Path(root)):
        if not f.get("accion") and _item_id(f) == iid and f.get("estado") == "pendiente":
            return dict(f)
    return None


def respuestas_para(root: Path, iid: str) -> list[dict]:
    """Devuelve las preguntas ya respondidas para un ítem o versión."""
    return [
        dict(f)
        for f in _cargar(Path(root))
        if not f.get("accion") and _item_id(f) == iid and f.get("estado") == "respondida"
    ]


def responder(
    root: Path, motor, referencia: str, respuesta: str, usuario: str = "", *, al_reactivar=None
) -> tuple[bool, str]:
    """Registra la respuesta a Q-XXXX (o ID de tarea con única pregunta) y desbloquea la ficha."""
    root = Path(root)
    ref = (referencia or "").strip()
    texto_resp = (respuesta or "").strip()
    if not ref or not texto_resp:
        return False, "Uso: /responder <Q-ID> <respuesta>"

    with bloqueo(root):
        filas = _cargar(root)
        candidatas = [f for f in filas if f.get("estado") == "pendiente" and (f.get("id") == ref or _item_id(f) == ref)]
        if len(candidatas) > 1:
            ids = ", ".join(f["id"] for f in candidatas)
            return False, f"Hay varias preguntas pendientes para {ref} ({ids}); indica el Q-ID exacto."
        if not candidatas:
            ya = next((f for f in filas if f.get("id") == ref and f.get("estado") == "respondida"), None)
            if ya:
                if ya.get("accion"):
                    return True, resultado(ya)
                return True, f"{ref} ({_item_id(ya)}) ya estaba respondida."
            ficha = motor.fichero_de(root, ref)
            if ficha:
                _, cuotas = motor.consumo_cuotas(root)
                if cuotas:
                    return False, f"{ref} no tiene pregunta humana pendiente; existe espera de cuota activa."
                fm = motor.frontmatter(ficha)
                return (
                    False,
                    f"{ref} no tiene pregunta humana pendiente (estado actual: {fm.get('status', 'desconocido')}).",
                )
            return False, f"No existe pregunta pendiente con referencia {ref}."

        objetivo = candidatas[0]
        iid = _item_id(objetivo)
        if objetivo.get("accion"):
            if ref != objetivo["id"] or texto_resp.casefold() not in ("sí", "si", "no"):
                return False, f"Indica {objetivo['id']} y responde sí o no. La aprobación sigue pendiente."
            _contestar(objetivo, "no" if texto_resp.casefold() == "no" else "sí", usuario)
            _guardar(root, filas)
            return True, resultado(objetivo)
        try:
            ficha = _ficha_activa(root, motor, iid)
            _contestar(objetivo, texto_resp, usuario)
            _guardar_con_ficha(
                root,
                filas,
                ficha,
                "planned",
                nota=f"### Respuesta humana ({objetivo['id']})\n{texto_resp}",
                responsable=f"Adevv por respuesta de {usuario or 'usuario local'}",
            )
        except (ValueError, OSError, entrega.EntregaError) as error:
            return False, f"{objetivo['id']} sigue pendiente. {error}"

        if not ficha:
            return True, f"Respuesta registrada en {objetivo['id']} para {iid}."
    if al_reactivar:
        al_reactivar(ficha)
    return True, f"Respuesta registrada en {objetivo['id']}; {iid} vuelve a planned."
