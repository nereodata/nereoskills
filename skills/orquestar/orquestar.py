#!/usr/bin/env python3
"""Orquestador ligero de Adevv: estado desde disco, modelos con reserva, métricas y revisión directa."""

import argparse
import contextlib
from datetime import datetime, timedelta
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unicodedata
import urllib.parse
import urllib.request
import uuid

# Soporte de importación tanto desde paquete instalado como desde ejecución directa del script
_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path and (_REPO_ROOT / "adevv").is_dir():
    sys.path.insert(0, str(_REPO_ROOT))

from adevv import backlog as altas_backlog  # noqa: E402
from adevv import (
    contexto_ejecucion,
    entrega,
    inventario,
    registro_metricas,
    revision_documental,
    supervision,
    yaml_lite,
)  # noqa: E402
from adevv.release_tools import motivo_apertura  # noqa: E402
from adevv.revisiones import (  # noqa: E402
    EVIDENCIAS,
    archivar_informe,
    carpetas_maestras,
    clave_version,
    declaracion,
    diagnostico_revision,
    evidencia_vigente,
    extraer_hallazgos_version,
    huella_producto,
    motivo_arquitectura,
    motivo_informe,
    motivo_revision,
    nombre_version,
    pide_humano,
    registrar_evidencia,
    sellar_informe,
    ultima_reparacion,
)
from adevv import store as _adevv_store  # noqa: E402


def get_active_version_dir() -> Path:
    return _adevv_store.get_active_version_dir()


def _cargar_hermano(nombre: str):
    spec = importlib.util.spec_from_file_location(f"adevv_{nombre}", Path(__file__).with_name(f"{nombre}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


metricas = _cargar_hermano("metricas")
perfiles = _cargar_hermano("perfiles")
intervencion = _cargar_hermano("intervencion")

yaml = yaml_lite
winreg = perfiles.winreg
ARNESES = perfiles.ARNESES
ArnesAusente = perfiles.ArnesAusente
ahora = perfiles.ahora
fecha_estado = perfiles.fecha_estado
config = perfiles.config
lista_reservas = perfiles.lista_reservas
ajustes = perfiles.ajustes
con_modelo = perfiles.con_modelo
base_comando_agente = perfiles.base_comando_agente
acceso_suscripcion_denegado = perfiles.acceso_suscripcion_denegado
espera_cuota = perfiles.espera_cuota
fallo_cuota = perfiles.fallo_cuota
recuperar_cuota = perfiles.recuperar_cuota
reset_cuotas = perfiles.reset_cuotas
consumo_cuotas = perfiles.consumo_cuotas
configuraciones_con_cuota = perfiles.configuraciones_con_cuota
informe_agentes = perfiles.informe_agentes
extraer_perfil = perfiles.extraer_perfil
lanzar = perfiles.lanzar
resolver_plazo = perfiles.resolver_plazo
TIMEOUT_PASO_S = perfiles.TIMEOUT_PASO_S
INACTIVIDAD_PASO_S = perfiles.INACTIVIDAD_PASO_S
GRACIA_CIERRE_JSON_S = perfiles.GRACIA_CIERRE_JSON_S
CUOTA_REINTENTO_S = perfiles.CUOTA_REINTENTO_S
INTENTOS_SUITE_POR_DIFICULTAD = 3

SKILL = Path(__file__).resolve().with_name("SKILL.md")
METRICAS = registro_metricas.ARCHIVO
LOG = "orquestar.log"
PID = "orquestar.pid"
PARADA = "orquestar.parar"
ESPERA = "orquestar.espera"
BUZON = "orquestar_buzon.jsonl"
TELEGRAM_SESIONES = "orquestar_telegram.json"
PROMPT_FILE_DEFAULT = "orquestar_prompt.txt"
PRODUCTO = "docs/review/versions/{v}-producto.md"
_GATEWAY_SOLO_AVISOS = "las credenciales globales solo se usan para avisos; configura .env en el proyecto para escuchar"
CERRADO = inventario.CERRADO
FUERA = CERRADO | {"blocked"}
PROPIOS = (
    METRICAS,
    EVIDENCIAS,
    LOG,
    PID,
    PARADA,
    ESPERA,
    BUZON + "*",
    TELEGRAM_SESIONES,
    PROMPT_FILE_DEFAULT,
    "telegram.pid",
    "telegram.log",
    "telegram.parar",
    intervencion.ARCHIVO,
    ".adevv-metricas/",
    ".adevv-documentacion/",
    ".env",
)


def buscar_ejecutable(nombre: str) -> str | None:
    return perfiles.buscar_ejecutable(nombre, winreg_mod=winreg)


def registrar(root: Path, datos: dict) -> None:
    registro_metricas.registrar(Path(root), datos)


def leer_metricas(root: Path, tolerar_ultima: bool = True) -> list[dict]:
    return registro_metricas.leer_registros(Path(root), tolerar_ultima=tolerar_ultima)


def registrar_ausencia(root: Path, paso: str, posicion: int, cfg_rol: dict) -> None:
    registrar(
        root,
        {
            "tipo": "arnes_ausente",
            "fecha": ahora(),
            "paso": paso,
            "posicion": posicion,
            "arnes": cfg_rol.get("harness", ""),
            "modelo": cfg_rol.get("model") or "predeterminado",
        },
    )


# ------------------------------------------------------------------ git y archivos


def _git_env() -> dict:
    return {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}


def git(*args: str, cwd: Path | None = None) -> str:
    try:
        r = subprocess.run(
            ["git", *args],
            cwd=str(cwd or Path.cwd()),
            env=_git_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except OSError:
        return ""


def excluir(root: Path) -> None:
    if os.environ.get("ORQUESTAR_PASO"):
        return  # El proceso padre ya preparó el repositorio. El agente no escribe en .git.
    local_git = Path(root) / ".git"
    if local_git.is_dir():
        comun = local_git
    elif local_git.is_file():
        comun = altas_backlog.git_comun(root)
    else:
        return
    excl = comun / "info" / "exclude"
    if not excl.parent.is_dir():
        return
    actual = excl.read_text(encoding="utf-8", errors="replace") if excl.exists() else ""
    faltan = [p for p in PROPIOS if p not in actual.splitlines()]
    if faltan:
        excl.write_text((actual.rstrip() + "\n" + "\n".join(faltan) + "\n").lstrip("\n"), encoding="utf-8")


def pid_vivo(root: Path, pid_file: str = PID) -> int | None:
    p = Path(root) / pid_file
    if not p.is_file():
        return None
    try:
        pid = int(p.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    if pid <= 0:
        return None
    if os.name == "nt":
        try:
            import ctypes

            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not h:
                return None
            codigo = ctypes.c_ulong()
            ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(codigo))
            ctypes.windll.kernel32.CloseHandle(h)
            return pid if (ok and codigo.value == 259) else None
        except Exception:
            return None
    try:
        os.kill(pid, 0)
        return pid
    except OSError:
        return None


def pid_huerfano(root: Path, pid_file: str = PID) -> int | None:
    p = Path(root) / pid_file
    if not p.is_file():
        return None
    try:
        pid = int(p.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    if pid <= 0 or pid_vivo(root, pid_file):
        return None
    return pid


class _DuplicadorSalida:
    def __init__(self, principal, copia):
        self._principal = principal
        self._copia = copia

    def write(self, texto: str) -> int:
        try:
            self._copia.write(texto)
            self._copia.flush()
        except (OSError, ValueError):
            pass
        if self._principal is not None:
            try:
                return self._principal.write(texto)
            except (OSError, ValueError, UnicodeEncodeError):
                pass
        return len(texto)

    def flush(self) -> None:
        try:
            self._copia.flush()
        except (OSError, ValueError):
            pass
        if self._principal is not None:
            try:
                self._principal.flush()
            except (OSError, ValueError):
                pass

    def __getattr__(self, nombre: str):
        if self._principal is None:
            raise AttributeError(nombre)
        return getattr(self._principal, nombre)


@contextlib.contextmanager
def _salida_con_log(root: Path):
    ruta_log = Path(root) / LOG
    try:
        copia = ruta_log.open("a", encoding="utf-8")
    except OSError:
        yield
        return
    mismo = False
    try:
        mismo = os.path.sameopenfile(sys.stdout.fileno(), copia.fileno())
    except (AttributeError, OSError, ValueError):
        mismo = False
    if mismo:
        copia.close()
        yield
        return
    prev = sys.stdout
    sys.stdout = _DuplicadorSalida(prev, copia)
    try:
        yield
    finally:
        sys.stdout = prev
        copia.close()


def escribir_pid(root: Path, pid_val: int, pid_file: str = PID) -> None:
    destino = Path(root) / pid_file
    temporal = destino.with_name(f"{pid_file}.{os.getpid()}.tmp")
    with registro_metricas.bloqueo(root):
        try:
            temporal.write_text(str(pid_val), encoding="utf-8")
            os.replace(temporal, destino)
        finally:
            temporal.unlink(missing_ok=True)


def limpiar_pid_si_coincide(root: Path, pid_esperado: int, pid_file: str = PID, limpiar_espera: bool = True) -> bool:
    destino = Path(root) / pid_file
    with registro_metricas.bloqueo(root):
        try:
            actual = int(destino.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return False
        if actual != pid_esperado:
            return False
        destino.unlink(missing_ok=True)
        if limpiar_espera and pid_file == PID:
            (Path(root) / ESPERA).unlink(missing_ok=True)
        return True


def es_propietario_pid(root: Path, pid_file: str = PID) -> bool:
    p = Path(root) / pid_file
    try:
        return p.is_file() and int(p.read_text(encoding="utf-8").strip()) == os.getpid()
    except (OSError, ValueError):
        return False


_RE_VERSION_ALMACEN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:[.\-+].*)?$")


def _version_activa_distinta(script: Path) -> tuple[Path, str] | None:
    try:
        p = Path(script).resolve()
        home = Path(os.environ.get("ADEVV_HOME") or Path.home() / ".adevv").resolve()
        versions = home / "versions"
        rel = p.relative_to(versions)
        version_dir = versions / rel.parts[0]
        datos = json.loads((home / "active.json").read_text(encoding="utf-8"))
        version = datos.get("version") if isinstance(datos, dict) else None
        if (
            not isinstance(version, str)
            or "/" in version
            or "\\" in version
            or ".." in version
            or not _RE_VERSION_ALMACEN.match(version)
        ):
            return None
        destino_dir = versions / version
        if destino_dir.parent != versions:
            return None
        destino = (destino_dir / p.relative_to(version_dir)).resolve()
        if destino != p and destino.is_file() and destino.is_relative_to(destino_dir):
            return destino, version
    except (OSError, ValueError, IndexError, RuntimeError):
        return None
    return None


def recargar_version(script: Path, root: Path, pid_file: str, estado_recarga: dict, etiqueta: str) -> bool:
    nueva = _version_activa_distinta(script)
    if nueva is None:
        return False
    destino, version = nueva
    m = _RE_VERSION_ALMACEN.match(version)
    if not m or tuple(int(n) for n in m.groups()) < (0, 5, 0):
        return False
    root = Path(root).resolve()
    if not es_propietario_pid(root, pid_file):
        return False
    argumentos = list(sys.argv[1:])
    try:
        texto = destino.read_text(encoding="utf-8")
    except OSError:
        return False
    for a in argumentos:
        op = a.split("=", 1)[0]
        if op.startswith("--") and f"'{op}'" not in texto and f'"{op}"' not in texto:
            return False
    pid = root / pid_file
    temporal = pid.with_suffix(".recarga.tmp")
    datos = {"root": str(root), "script": str(destino), "estado": estado_recarga}
    env = {**os.environ, "ADEVV_RECARGA": json.dumps(datos), "PYTHONIOENCODING": "utf-8"}
    opciones = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    registro = root / ("telegram.log" if etiqueta == "gateway" else LOG)
    hijo = None
    try:
        with registro.open("a", encoding="utf-8") as log:
            hijo = subprocess.Popen(
                [sys.executable, "-u", str(destino), *argumentos],
                cwd=root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                **opciones,
            )
            temporal.write_text(str(hijo.pid), encoding="utf-8")
            os.replace(temporal, pid)
    except OSError:
        if hijo is not None:
            hijo.terminate()
            hijo.wait()
        temporal.unlink(missing_ok=True)
        return False
    return True


def recibir_recarga(root: Path, pid_file: str, script: Path):
    texto = os.environ.pop("ADEVV_RECARGA", None)
    if texto is None:
        return None
    datos = json.loads(texto)
    if datos["root"] != str(Path(root).resolve()) or datos["script"] != str(Path(script).resolve()):
        raise ValueError("Transferencia de recarga destinada a otro proceso")
    for _ in range(100):
        if es_propietario_pid(root, pid_file):
            return datos["estado"]
        time.sleep(0.05)
    raise RuntimeError("No se publicó el PID de la recarga")


# ------------------------------------------------------------------ backlog y estado


def vkey(valor):
    return clave_version(valor)


def frontmatter(path: Path | None) -> dict:
    return perfiles.frontmatter_ficha(path)


def backlog_dirs(root: Path) -> tuple[Path, Path]:
    return carpetas_maestras(Path(root))


def fichero_de(root: Path, iid: str) -> Path | None:
    if not iid:
        return None
    for carpeta in backlog_dirs(root):
        if not carpeta.is_dir():
            continue
        for f in sorted(carpeta.glob("*.md")):
            if str(frontmatter(f).get("id") or "") == iid:
                return f
    return None


def backlog(root: Path, *, carpetas: tuple[Path, Path] | None = None) -> list[dict]:
    root = Path(root)
    tasks_dir, bugs_dir = carpetas if carpetas is not None else backlog_dirs(root)
    items = []
    for iid, (f, fm) in inventario.fichas(root, (bugs_dir, tasks_dir), frontmatter).items():
        paso_def = "bug-fix" if f.parent == bugs_dir else "task-dev"
        deps = fm.get("depende_de")
        if isinstance(deps, str):
            deps = [deps] if deps.strip() else []
        elif not isinstance(deps, list):
            deps = []
        try:
            peso = int(fm.get("weight", 100))
        except (TypeError, ValueError):
            peso = 100
        items.append(
            {
                "id": iid,
                "title": str(fm.get("title") or iid),
                "version": str(fm.get("version") or "").strip(),
                "status": str(fm.get("status") or "backlog").strip().lower(),
                "paso": "bug-fix" if iid.startswith("B-") else paso_def,
                "dificultad": str(fm.get("dificultad") or "media").strip().lower(),
                "weight": peso,
                "depende_de": [str(d).strip() for d in deps if str(d).strip()],
                "pendiente_de": str(fm.get("pendiente_de") or "").strip(),
                "suite_ronda": fm.get("suite_ronda"),
                "path": f,
            }
        )
    return items


def errores_dependencias(items: list[dict]) -> list[str]:
    por_id = {i["id"]: i for i in items}
    errores = []
    for item in items:
        if item.get("status") in CERRADO:
            continue
        vk_i = vkey(item.get("version"))
        for dep in item.get("depende_de") or ():
            if dep not in por_id:
                errores.append(f"{item['id']} depende de {dep}, que no existe")
                continue
            vk_d = vkey(por_id[dep].get("version"))
            if vk_i and vk_d and vk_d > vk_i:
                errores.append(
                    f"{item['id']} ({item['version']}) depende de {dep} en versión posterior ({por_id[dep]['version']})"
                )
    # Ciclos simples
    visitados = {}

    def dfs(nid: str) -> bool:
        est = visitados.get(nid, 0)
        if est == 1:
            return True
        if est == 2 or nid not in por_id:
            return False
        visitados[nid] = 1
        for d in por_id[nid].get("depende_de") or ():
            if dfs(d):
                return True
        visitados[nid] = 2
        return False

    for i in items:
        if dfs(i["id"]):
            errores.append(f"Ciclo de dependencias detectado en {i['id']}")
            break
    return errores


def revisada(root: Path, iid: str) -> bool:
    root = Path(root)
    return motivo_revision(root, iid, fichero_de(root, iid), backlog_dirs(root)) == ""


def decision_producto(path: Path) -> str:
    if not Path(path).is_file():
        return ""
    for linea in Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[:10]:
        m = re.search(r"Decisi[oó]n\s*:\**\s*(PENDIENTE|APLICAR|APLICADA)\b", linea, re.I)
        if m:
            return m.group(1).upper()
    return ""


def _producto_activa(root: Path, version: str) -> bool:
    prod = config(root).get("producto")
    if prod is True:
        return True
    if isinstance(prod, list):
        return any(vkey(x) == vkey(version) for x in prod)
    return False


def estado(root: Path, docs: str = "docs/requirements") -> tuple:
    """Deduce del disco la siguiente acción sin efectos secundarios."""
    root = Path(root)
    try:
        contexto_ejecucion.cargar_politica(root)
    except ValueError as exc:
        return ("PARAR", f"Política de ejecución inválida: {exc}")

    if not (root / "task_config.yaml").is_file():
        return ("PARAR", "Falta task_config.yaml en la raíz del proyecto.")

    try:
        cfg = inventario.configuracion(root)
        carpetas = carpetas_maestras(root, cfg)
        items = backlog(root, carpetas=carpetas)
        rama_actual = git("branch", "--show-current", cwd=root)
        activa = None if rama_actual == "main" else inventario.comprobar_rama(rama_actual, cfg)
    except (ValueError, OSError, entrega.EntregaError) as error:
        return ("PARAR", str(error))

    docs_dir = root / docs
    if (docs_dir / "requirements.md").is_file():
        if not (docs_dir / "req_analysis.md").is_file():
            return ("PASO", "ciclo-requisitos", None)
        if not (docs_dir / "platform_plan.md").is_file():
            return ("PASO", "platform-plan", None)
        rev_plat = docs_dir / "platform_review.md"
        if not rev_plat.is_file() or motivo_informe(rev_plat) not in ("",):
            if rev_plat.is_file() and motivo_informe(rev_plat) == "informe rechazado":
                return ("PARAR", f"Revisión de plataforma rechazada en {rev_plat.relative_to(root).as_posix()}.")
            return ("PASO", "revisar-plataforma", None)
        if not (docs_dir / "work_plan.md").is_file():
            return ("PASO", "work-plan", None)

    if activa is None and (docs_dir / "requirements.md").is_file() and not items:
        return ("PASO", "work-plan", None)
    if activa is None:
        abiertas = [vkey(i["version"]) for i in items if vkey(i["version"]) and i["status"] not in CERRADO]
        if not abiertas:
            return ("FIN", "No quedan tareas con versión pendientes.")
        v = nombre_version(min(abiertas))
        motivo = motivo_apertura(root, rama_actual, v)
        return ("PARAR", motivo) if motivo else ("PASO", "start-version", v)

    vk = activa
    v = nombre_version(vk)
    anteriores = [
        i["id"] for i in items if i["status"] not in CERRADO and vkey(i["version"]) and vkey(i["version"]) < vk
    ]
    if anteriores:
        return ("PARAR", f"Trabajo pendiente anterior a {v}: {', '.join(anteriores)}.")
    errs = errores_dependencias([i for i in items if not vkey(i["version"]) or vkey(i["version"]) <= vk])
    if errs:
        return ("PARAR", f"Dependencias inválidas en el backlog: {'; '.join(errs)}")

    suyas = [i for i in items if vkey(i["version"]) == vk]
    if not suyas:
        return ("PARAR", f"No hay fichas para la versión activa {v}. Revisa el inventario local.")
    por_id = {i["id"]: i for i in items}

    # 1. La implementación completada requiere dictamen independiente o exención explícita.
    for item in suyas:
        if item["status"] != "completed":
            continue
        motivo = motivo_revision(root, item["id"], item["path"], datos=item)
        if motivo.startswith("el informe corresponde"):
            return ("PARAR", f"{item['id']}: {motivo}. Conserva ambos trabajos y comprueba la ruta del dictamen.")
        if motivo:
            return ("PASO", "revisar-tarea", item["id"], rama_actual)

    # 2. Siguiente tarea o bug elegible (en curso primero, luego bugs, luego por weight)
    elegibles = [
        i
        for i in suyas
        if i["status"] in ("in_progress", "planned")
        and all(por_id.get(d, {}).get("status") == "completed" for d in i["depende_de"])
    ]
    if elegibles:
        elegibles.sort(
            key=lambda i: (
                0 if i["status"] == "in_progress" else 1,
                0 if i["paso"] == "bug-fix" else 1,
                i["weight"],
                i["id"],
            )
        )
        sig = elegibles[0]
        return ("PASO", sig["paso"], sig["id"], rama_actual)

    # 3. Sin tareas elegibles: comprobar bloqueos antes del cierre
    bloqueadas = [i["id"] for i in suyas if i["status"] == "blocked"]
    en_espera = [i["id"] for i in suyas if i["status"] not in FUERA]
    if bloqueadas or en_espera:
        partes = []
        if bloqueadas:
            partes.append(f"bloqueadas {', '.join(bloqueadas)}")
        if en_espera:
            partes.append(f"en espera {', '.join(en_espera)}")
        return ("PARAR", f"Bloqueos en {v}: {'; '.join(partes)}.")

    revision_doc = revision_documental.consultar(root, v)
    if revision_doc is not None:
        informe_doc = revision_doc.vigente()
        if informe_doc is None or informe_doc["correcciones"]:
            return ("PASO", "revisar-documentacion", v, rama_actual)

    # 4. Cierre de versión: revisión transversal y producto opcional
    arq = root / f"docs/review/versions/{v}-arquitectura.md"
    mot_arq = motivo_arquitectura(arq, suyas, v)
    if mot_arq == "informe rechazado":
        pregunta_pend = intervencion.pendiente_para(root, v)
        if pregunta_pend:
            return (
                "PARAR",
                f"Pregunta humana pendiente para {v} ({pregunta_pend['id']}): {pregunta_pend['pregunta']}",
            )
        _, huella_arq = declaracion(arq.read_text(encoding="utf-8", errors="replace"))
        if huella_arq and huella_arq != huella_producto(root):
            return ("PASO", "revisar-version", v, rama_actual)
        return ("PASO", "resolver-version", v, rama_actual)
    if mot_arq:
        return ("PASO", "revisar-version", v, rama_actual)

    informe_prod = root / PRODUCTO.format(v=v)
    if _producto_activa(root, v) and not informe_prod.is_file():
        return ("PASO", "revisar-producto", v, rama_actual)
    dec_prod = decision_producto(informe_prod)
    if dec_prod == "APLICAR":
        return ("PASO", "aplicar-producto", v, rama_actual)
    if dec_prod == "PENDIENTE":
        return (
            "PARAR",
            f"Versión {v} terminada. Revisa docs/review/versions/{v}-revision.md y decide {PRODUCTO.format(v=v)}.",
        )

    return (
        "PARAR",
        f"Versión {v} terminada. Revisa docs/review/versions/{v}-revision.md: registra defectos con /bug-add o cierra con /release, y relanza.",
    )


# ------------------------------------------------------------------ prompts y verificación


def es_repositorio_fuente_adevv(root: Path) -> bool:
    root = Path(root)
    return (root / "adevv" / "_build.py").is_file() and (root / "skills" / "orquestar" / "SKILL.md").is_file()


def es_carpeta_personal(root: Path) -> bool:
    sim = os.environ.get("ADEVV_SIMULATED_HOME")
    if sim and Path(sim).resolve() == Path(root).resolve():
        return True
    return Path(root).resolve() == Path.home().resolve()


def es_raiz_de_unidad(root: Path) -> bool:
    sim = os.environ.get("ADEVV_SIMULATED_DRIVE_ROOT")
    if sim and Path(sim).resolve() == Path(root).resolve():
        return True
    p = Path(root).resolve()
    return p.parent == p


def construir_prompt_paso(root: Path, paso: str, arg: str | None) -> str:
    """Construye el mandato directo para un paso citando rutas absolutas instaladas."""
    root = Path(root)
    version_dir = get_active_version_dir()
    dif = perfiles.dificultad_de(root, arg, fichero_de)
    rol, _ = perfiles.rol_de(root, paso, dificultad=dif, iid=arg, fichero_fn=fichero_de)
    persona = (version_dir / "agents" / f"{rol}.md").resolve()
    skill_orquestar = (version_dir / "skills" / "orquestar" / "SKILL.md").resolve()
    skills_dir = (version_dir / "skills").resolve()
    politica = contexto_ejecucion.cargar_politica(root)

    skill_paso = skills_dir / ("revisar-producto" if paso == "aplicar-producto" else paso) / "SKILL.md"
    cabecera = _instrucciones(persona, skill_orquestar, skill_paso)
    args_str = f' con "{arg}"' if arg else ""
    cuerpo = (
        f'Ejecuta en modo orquestado el paso "{paso}"{args_str}. '
        "Usa --preguntar solo ante un bloqueo externo real. Comunica decisiones delicadas con --avisar. "
        "Deja las excepciones sin ejecutar hasta que el usuario las apruebe. "
        'Verifica con `adevv orquestar --verificar "<comando de pruebas>"` y, si necesitas invocar a Hades manualmente, usa `adevv orquestar --agente hades`.'
    )
    aviso_fuente = (
        "\nEdita el árbol de trabajo de este repositorio, en cualquier ruta que haga falta "
        "(skills/, agents/, workflows/, adevv/, tests/, docs/…), nunca la copia instalada desde la que lees skills y agentes."
        if es_repositorio_fuente_adevv(root)
        else ""
    )
    contexto_extra = ""
    if arg and paso in ("task-dev", "bug-fix"):
        rev = root / "docs" / "review" / "code_reviews" / f"{arg}-code-review.md"
        if rev.is_file() and motivo_informe(rev) == "informe rechazado":
            contexto_extra = (
                f"\n\nCorrige los hallazgos pendientes en `{rev.relative_to(root).as_posix()}` antes de cerrar."
            )
            evaluacion = rev.with_name(f"{arg}-replanteamiento.md")
            if evaluacion.is_file():
                contexto_extra += (
                    f" Lee también la decisión independiente en `{evaluacion.relative_to(root).as_posix()}`."
                )
    elif arg and paso == "resolver-version":
        arq = root / "docs" / "review" / "versions" / f"{arg}-arquitectura.md"
        contexto_extra = (
            f"\n\nResuelve de forma autónoma los hallazgos bloqueantes (`para: desarrollador`, `para: especificador`, "
            f"`destino: resolver`, 🔴/🟠) de `{arq.relative_to(root).as_posix()}` (los de `destino: registrar` ya "
            f"se registraron como deuda y los de `destino: descartar` se ignoran). Verifica con tests. "
            f"Solo si algún hallazgo bloqueante requiere una decisión de producto, negocio o alcance que no debas asumir, "
            f'regístrala con `adevv orquestar --preguntar {arg} "<pregunta concreta>"` y termina.'
        )
        respuestas = intervencion.respuestas_para(root, arg)
        if respuestas:
            bloques = "\n".join(
                f"- **{r['id']}**: {r.get('pregunta', '')} -> **Respuesta:** {r.get('respuesta', '')}"
                for r in respuestas
            )
            contexto_extra += f"\n\nDecisiones humanas recibidas para {arg}:\n{bloques}"
    return (
        f"{cabecera}{cuerpo}{aviso_fuente}\n\nPolítica activa ({politica['path']}):\n{politica['text'].strip()}{contexto_extra}"
        "\nTrabaja solo en el proyecto. No escribas en Git ni cambies de rama. "
        "Deja las ediciones sin preparar. El motor de Adevv hará el commit local tras validar el paso."
    )


def _instrucciones(*rutas):
    """Incluir la guía instalada para los agentes que solo pueden leer el proyecto."""
    return "".join(
        f'\nInstrucciones de "{ruta}"\n{ruta.read_text(encoding="utf-8")}\n' for ruta in rutas if ruta.is_file()
    )


def construir_prompt_agente(root: Path, rol: str, prompt: str) -> str:
    """Construye el prompt para un rol específico (--agente o revisión directa)."""
    root = Path(root)
    version_dir = get_active_version_dir()
    paso = os.environ.get("ORQUESTAR_PASO", "")
    iid = os.environ.get("ORQUESTAR_ID", "")
    dif = perfiles.dificultad_de(root, iid, fichero_de) if iid else "media"
    cfg = ajustes(config(root).get(rol, {}), paso, dificultad=dif)
    inst = cfg.get("instructions")
    if inst:
        p_inst = (root / inst).resolve()
        entrega.comprobar_ruta(root.resolve(), p_inst)
    else:
        p_inst = version_dir / "agents" / f"{rol}.md"
    cabecera = _instrucciones(p_inst)
    if rol == "hades":
        skill = "review-design" if prompt.startswith("Aplica review-design") else "review-code"
        cabecera += _instrucciones(version_dir / "skills" / skill / "SKILL.md")
    if es_repositorio_fuente_adevv(root):
        cabecera += (
            "Edita el árbol de trabajo de este repositorio, en cualquier ruta que haga falta "
            "(skills/, agents/, workflows/, adevv/, tests/, docs/…), nunca la copia instalada desde la que lees skills y agentes.\n\n"
        )
    return cabecera + prompt.strip() + "\nTrabaja solo en el proyecto. No cambies de rama ni escribas en Git."


def verificar(root: Path, comando: str, iid: str = "") -> int:
    """Ejecuta un comando de verificación reutilizando evidencias de la misma huella de producto."""
    codigo, _, _ = _verificar(root, comando, iid)
    return codigo


def _verificar(root: Path, comando: str, iid: str = "", *, capturar: bool = False) -> tuple[int, str, str]:
    root = Path(root)
    excluir(root)
    huella = huella_producto(root)
    if evidencia_vigente(root, huella, comando):
        registrar(
            root,
            {
                "tipo": "verificacion",
                "fecha": ahora(),
                "id": iid or os.environ.get("ORQUESTAR_ID", ""),
                "comando": comando,
                "arbol": huella,
                "reutilizada": True,
                "codigo": 0,
            },
        )
        print(f"[orquestar] verificación reutilizada en verde ({comando})", flush=True)
        return 0, huella, ""

    t0 = time.monotonic()
    salida = ""
    if capturar:
        print(f"[orquestar] ejecutando suite de cierre ({comando})", flush=True)
        with tempfile.TemporaryFile() as captura:
            res = subprocess.run(comando, cwd=str(root), shell=True, stdout=captura, stderr=subprocess.STDOUT)
            final = captura.seek(0, os.SEEK_END)
            captura.seek(max(0, final - 8000))
            salida = captura.read().decode("utf-8", errors="replace").strip()
        if salida:
            print(salida, flush=True)
    else:
        res = subprocess.run(comando, cwd=str(root), shell=True)
    dur = round(time.monotonic() - t0)
    registrar_evidencia(root, huella, comando, res.returncode, dur)
    registrar(
        root,
        {
            "tipo": "verificacion",
            "fecha": ahora(),
            "id": iid or os.environ.get("ORQUESTAR_ID", ""),
            "comando": comando,
            "arbol": huella,
            "reutilizada": False,
            "codigo": res.returncode,
            "duracion_s": dur,
        },
    )
    return res.returncode, huella, salida


# ------------------------------------------------------------------ invocación de roles y pasos directos


def _pregunta_pendiente(root, iid):
    pregunta = intervencion.pendiente_para(root, iid) if iid else None
    if pregunta:
        return f"{pregunta['id']}: {pregunta['pregunta']}"
    if iid and iid.startswith(("T-", "B-")):
        ficha = fichero_de(root, iid)
        if ficha:
            entrega.comprobar_ruta(root, ficha)
            fm = frontmatter(ficha)
            if fm.get("status") == "blocked" and fm.get("pendiente_de") == "humano":
                return f"{iid} requiere intervención humana. {ficha.read_text(encoding='utf-8').strip()[-300:]}"
    return ""


def _invocar_con_reservas(
    root: Path,
    rol: str,
    paso: str,
    iid: str,
    prompt_final: str,
    reanudar=None,
    *,
    informes=(),
    sesiones=None,
    prompt_reanudacion=None,
) -> tuple[int, dict, str]:
    """Ejecuta un rol probando reservas ante cuota agotada, acceso denegado, timeout/inactividad o arnés ausente."""
    if reanudar:
        # Mantener el candidato que trabajaba incluso si la ficha cambió durante el intento.
        cfg_base = reanudar["candidato"]
        solicitado = reanudar["solicitado"]
    else:
        dif = perfiles.dificultad_de(root, iid, fichero_de)
        _, cfg_base = perfiles.rol_de(root, paso, dificultad=dif, iid=iid, fichero_fn=fichero_de, rol_explicito=rol)
        solicitado = perfiles.perfil_visible(cfg_base)
    contexto_perfil = {"perfil_solicitado": solicitado} if iid else {}

    def sin_arranque(codigo: int, motivo: str) -> tuple[int, dict, str]:
        return codigo, {**contexto_perfil, "modelos": {}, "motivo": motivo, "sin_arranque": True}, motivo

    cfg_root = config(root)
    candidatos = [cfg_base] if reanudar or cfg_base.get("estricto") else [cfg_base] + lista_reservas(cfg_base)
    disponibles = configuraciones_con_cuota(root, candidatos)
    perfil_solicitado = [solicitado["arnes"], solicitado["modelo"], solicitado.get("esfuerzo")]
    hilo_anterior = sesiones.get(rol, {}) if sesiones is not None else {}
    if not reanudar and hilo_anterior.get("solicitado") == perfil_solicitado:
        # Una reserva que ya hizo trabajo conserva su hilo mientras siga disponible.
        disponibles.sort(
            key=lambda c: (
                [c.get("harness", "agy"), c.get("model") or "predeterminado", c.get("effort")]
                != hilo_anterior.get("perfil")
            )
        )
    if not disponibles:
        motivo = (
            f"Perfil estricto: {solicitado['arnes']}/{solicitado['modelo']} está en espera de cuota."
            if solicitado["estricto"]
            else "Todos los candidatos del rol están en espera de cuota."
        )
        codigo, datos, _ = sin_arranque(75, motivo)
        # La espera ya está contabilizada. No renovar el bloqueo de cuota al consultarlo.
        registrar(
            root,
            {**datos, "tipo": "espera_cuota", "fecha": ahora(), "rol": rol, "paso": paso, "id": iid, "codigo": codigo},
        )
        return codigo, {**datos, "sin_cuota": True}, motivo

    ultimo_ausente = sin_arranque(1, "Sin candidatos ejecutables.")
    ultimo_operacional: tuple[int, dict, str] | None = None
    ultimo_cuota: tuple[int, dict, str] | None = None
    ultimo_denegado: tuple[int, dict, str] | None = None
    intentos_no_cuota: list[tuple[int, dict]] = []

    def _volcar_intermedios(excluir_m: dict | None = None) -> None:
        for cod_i, m_i in intentos_no_cuota:
            if m_i is excluir_m:
                continue
            registrar(
                root,
                {
                    **m_i,
                    "tipo": "agente" if rol == "hades" else "paso",
                    "fecha": ahora(),
                    "rol": rol,
                    "paso": paso,
                    "id": iid,
                    "codigo": cod_i,
                },
            )

    for idx, cand in enumerate(disponibles):
        harness = cand.get("harness", "agy")
        modelo = cand.get("model") or "predeterminado"
        if any(str(cand.get(campo) or "").lstrip().startswith("-") for campo in ("model", "effort")):
            ultimo_ausente = sin_arranque(1, "Modelo o esfuerzo inválido en el perfil.")
            continue
        perfil_hilo = [harness, modelo, cand.get("effort")]
        anterior = sesiones.get(rol, {}) if sesiones is not None else {}
        sesion = (
            reanudar.get("sesion")
            if reanudar
            else (supervision.sesion_valida(anterior.get("sesion")) if anterior.get("perfil") == perfil_hilo else None)
        )
        plantilla = base_comando_agente(harness, "{prompt}", sesion=sesion)
        if not plantilla:
            ultimo_ausente = sin_arranque(
                1, f"Sin aislamiento compatible para {harness}. No se ejecutó el modelo ni su esfuerzo."
            )
            continue
        if cand.get("effort") and not perfiles.admite_esfuerzo(harness):
            ultimo_ausente = sin_arranque(1, f"No se puede indicar el esfuerzo {cand['effort']} en {harness}.")
            continue
        exe = buscar_ejecutable(plantilla[0])
        if not exe:
            registrar_ausencia(root, paso, idx, cand)
            ultimo_ausente = sin_arranque(127, f"Arnés ausente: {plantilla[0]}")
            continue

        if cand is not cfg_base and solicitado["fijado_por_ficha"]:
            print(
                f"[orquestar] AVISO: {paso} {iid}, usando reserva {harness}/{modelo} "
                f"en vez de {solicitado['arnes']}/{solicitado['modelo']}.",
                flush=True,
            )
        if anterior and not sesion and anterior.get("perfil") != perfil_hilo:
            print(f"[orquestar] AVISO: {rol} {iid}, cambio de modelo; se abre un hilo nuevo.", flush=True)
        env = os.environ.copy()
        env["ORQUESTAR_PASO"] = paso
        env["ORQUESTAR_ID"] = iid or ""
        if harness == "codex" and os.name == "nt":
            env.pop("CODEX_WINDOWS_REGISTERED_CORE", None)

        timeout, inactividad = perfiles.plazos_arnes(cand, cfg_root)

        def invocar_hilo(sesion_actual):
            plantilla_actual = base_comando_agente(harness, "{prompt}", sesion=sesion_actual)
            mandato = prompt_reanudacion if sesion_actual and prompt_reanudacion else prompt_final
            base_cmd = [exe] + [(mandato if tok == "{prompt}" else tok) for tok in plantilla_actual[1:]]
            cmd = con_modelo(base_cmd, harness, cand)
            entrada = None if "{prompt}" in plantilla_actual[1:] else mandato
            metricas_paso = root / METRICAS
            inicio = metricas_paso.stat().st_size if metricas_paso.exists() else 0
            try:
                return lanzar(
                    cmd,
                    root,
                    harness,
                    entrada=entrada,
                    timeout=timeout,
                    env=env,
                    inactividad=inactividad,
                    modelo=modelo,
                    contexto={"rol": rol, "paso": paso, "id": iid, "esfuerzo": cand.get("effort")},
                    pendiente=lambda: _pregunta_pendiente(root, iid),
                    informes=informes,
                )
            except OSError as exc:
                return 1, {"sin_arranque": True}, f"Fallo de arranque: {exc}"
            finally:
                if not os.environ.get("ORQUESTAR_PASO"):
                    _comunicar_avisos(root, inicio)

        codigo, m, salida = invocar_hilo(sesion)
        if sesiones is not None and sesion and codigo and supervision.sesion_perdida(salida):
            if not (root / PARADA).exists() and (not (root / ".git").exists() or not entrega.cambios(root)):
                print(f"[orquestar] AVISO: {rol} {iid}, hilo perdido; se abre uno nuevo.", flush=True)
                registrar(
                    root,
                    {
                        "tipo": "supervision",
                        "fecha": ahora(),
                        "rol": rol,
                        "paso": paso,
                        "id": iid,
                        "diagnostico": "sesion_perdida",
                        "decision": "hilo_nuevo",
                    },
                )
                sesiones.pop(rol, None)
                sesion = None
                codigo, m, salida = invocar_hilo(None)
        m.update(contexto_perfil, arnes=harness, modelo=modelo, esfuerzo=cand.get("effort"))
        if sesiones is not None:
            hilo = supervision.sesion_valida(m.get("sesion")) or (sesion if not codigo else None)
            if hilo and not (codigo and supervision.sesion_perdida(salida)):
                m["sesion"] = hilo
                sesiones[rol] = {"perfil": perfil_hilo, "solicitado": perfil_solicitado, "sesion": hilo}
            elif not codigo or (sesion and supervision.sesion_perdida(salida)):
                sesiones.pop(rol, None)

        pregunta = _pregunta_pendiente(root, iid)
        motivo = m.get("intervencion") or pregunta
        if (
            not motivo
            and not acceso_suscripcion_denegado(harness, salida)
            and (codigo or rol != "hades" or paso not in perfiles.REVISION)
        ):
            motivo = supervision.motivo_humano(codigo, salida)
        if motivo:
            _volcar_intermedios()
            return codigo if pregunta else codigo or 1, {**m, "intervencion": motivo}, salida
        if codigo == 0:
            _volcar_intermedios()
            recuperar_cuota(root, harness, modelo)
            return 0, m, salida

        hay_reserva = idx + 1 < len(disponibles) and not (root / PARADA).exists()
        if hay_reserva and (root / ".git").exists() and entrega.cambios(root):
            hay_reserva = False

        if acceso_suscripcion_denegado(harness, salida):
            m_den = {
                **m,
                "acceso_denegado": True,
                "fallo_arnes": True,
                "diagnostico": "acceso_denegado",
                "decision": "reserva" if hay_reserva else "parar",
            }
            ultimo_denegado = (codigo, m_den, salida)
            intentos_no_cuota.append((codigo, m_den))
            if not hay_reserva:
                break
            continue

        if codigo != 124 and espera_cuota(salida) is not None:
            datos_cuota = fallo_cuota(root, harness, modelo, salida)
            m.update(datos_cuota, diagnostico="cuota", decision="reserva" if hay_reserva else "esperar_cuota")
            registrar(
                root,
                {
                    **m,
                    "tipo": "agente" if rol == "hades" else "paso",
                    "fecha": ahora(),
                    "rol": rol,
                    "paso": paso,
                    "id": iid,
                    "codigo": codigo,
                },
            )
            ultimo_cuota = (75, m, salida)
            if not hay_reserva:
                break
            continue

        m["fallo_arnes"] = True
        candidato_fallido = {k: cand[k] for k in ("harness", "model", "effort", "estricto") if k in cand}
        candidato_fallido.update(timeout_s=timeout or 0, inactividad_s=inactividad or 0)
        ultimo_operacional = (codigo, m, salida)
        intentos_no_cuota.append((codigo, m))
        if not hay_reserva:
            break
        m.update(diagnostico="fallo_tecnico", decision="reserva")
        motivo_t = "inactividad" if m.get("inactividad") else ("timeout" if codigo == 124 else f"código {codigo}")
        print(
            f"[orquestar] AVISO: {harness}/{modelo} falló ({motivo_t}) en {paso} {iid}; conmutando a reserva...",
            flush=True,
        )

    if ultimo_operacional is not None:
        _volcar_intermedios(excluir_m=ultimo_operacional[1])
        fallido = ultimo_operacional[1]
        fallido["_reanudacion"] = {"candidato": candidato_fallido, "solicitado": solicitado}
        return ultimo_operacional
    if ultimo_cuota is not None:
        _volcar_intermedios()
        return ultimo_cuota
    if ultimo_denegado is not None:
        _volcar_intermedios(excluir_m=ultimo_denegado[1])
        return ultimo_denegado
    return ultimo_ausente


def _restaurar_informe(ruta: Path, anterior: bytes | None) -> None:
    """Un intento fallido no debe dejar un dictamen que libere la siguiente selección."""
    if anterior is None:
        ruta.unlink(missing_ok=True)
    elif not ruta.is_file() or ruta.read_bytes() != anterior:
        ruta.write_bytes(anterior)


def _comprobar_objetivo(root, iid):
    if vkey(iid):
        inventario.comprobar_trabajo(root, version=iid)
    else:
        inventario.comprobar_trabajo(root, iid)


def _invocar_supervisado(
    root, rol, paso, iid, mandato, reintentos, *, ref=None, informes=(), sesiones=None, prompt_reanudacion=None
):
    """Recuperar dentro del mismo paso, antes de validar o confirmar la entrega parcial."""
    recuperacion = supervision.Recuperacion(supervision.limite(config(root), reintentos))
    reanudar = None
    rutas_informe = tuple(ruta for ruta, _ in informes)
    opciones = {"informes": rutas_informe} if rutas_informe else {}
    if sesiones is not None:
        opciones.update(sesiones=sesiones, prompt_reanudacion=prompt_reanudacion)
    while True:
        args = (root, rol, paso, iid, mandato)
        codigo, m, salida = (
            _invocar_con_reservas(*args, reanudar, **opciones) if reanudar else _invocar_con_reservas(*args, **opciones)
        )
        contexto = m.pop("_reanudacion", None)
        if m.get("sin_cuota"):
            return codigo, m, salida
        pregunta = _pregunta_pendiente(root, iid)
        motivo = m.get("intervencion") or pregunta
        if pregunta and paso in ("task-dev", "bug-fix") and (codigo == 0 or m.get("intervencion")):
            m.update(intervencion=pregunta, diagnostico="intervencion", decision="parar", codigo_arnes=codigo)
            return 0, m, salida
        if not motivo and codigo:
            motivo = supervision.motivo_humano(codigo, salida)
        if motivo or m.get("sin_arranque"):
            m["intervencion"] = motivo or salida
            codigo = codigo or 1
        if not codigo:
            if recuperacion.fallos:
                m.update(diagnostico="recuperado", decision="continuar")
            return codigo, m, salida

        diagnostico, decision = recuperacion.decidir(codigo, m, salida, supervision.huella(root, iid, rutas_informe))
        if (root / PARADA).exists():
            diagnostico, decision = "parada_solicitada", "parar"
        m.update(diagnostico=diagnostico, decision=decision)
        if decision == "parar":
            if m.get("intervencion"):
                detalle = m["intervencion"]
            elif m.get("sin_progreso"):
                detalle = "El arnés sigue emitiendo salida sin avances observables."
            elif m.get("inactividad"):
                detalle = "El arnés dejó de emitir actividad y no hay avances observables."
            else:
                detalle = salida.strip()[-500:] or f"Código {codigo}"
            mensaje = f"{rol} {paso} {iid} detenido ({diagnostico.replace('_', ' ')}). {detalle}"
            print(f"[orquestar] {mensaje}", flush=True)
            if diagnostico != "parada_solicitada":
                avisar(root, "error", mensaje)
            return codigo, m, salida

        if ref:
            entrega.verificar_referencia(root, ref)
        if (root / ".git").exists() and iid and paso != "start-version":
            try:
                _comprobar_objetivo(root, iid)
            except (ValueError, OSError) as error:
                raise entrega.EntregaError(str(error)) from error
        for ruta, anterior in informes:
            entrega.comprobar_ruta(root, ruta)
            _restaurar_informe(ruta, anterior)
        registrar(
            root,
            {
                **m,
                "tipo": "agente" if rol == "hades" or paso == "manual" else "paso",
                "fecha": ahora(),
                "rol": rol,
                "paso": paso,
                "id": iid,
                "codigo": codigo,
            },
        )
        sesion = supervision.sesion_valida(m.get("sesion")) or (reanudar or {}).get("sesion")
        if sesion and supervision.sesion_perdida(salida):
            sesion = None
        reanudar = {**contexto, "sesion": sesion} if contexto else None
        print(
            f"[orquestar] {rol} {paso} {iid}: {diagnostico}, reintento inmediato {len(recuperacion.fallos)}/{recuperacion.tope}.",
            flush=True,
        )


def _conservar_pendiente(ruta, anterior):
    """Aparta una edición sin autoridad para sustituir el informe y conserva ambos textos."""
    if ruta.is_file():
        with tempfile.NamedTemporaryFile(
            dir=ruta.parent, prefix=ruta.name + ".", suffix=".pendiente", delete=False
        ) as copia:
            copia.write(ruta.read_bytes())
        print(f"[orquestar] Revisión sin confirmar guardada en {copia.name}", flush=True)
    _restaurar_informe(ruta, anterior)


def _dictamen_individual(root, iid, ficha, informe, anterior, salida, *, completada_al_inicio):
    """Admite solo el informe nuevo de Hades o su respuesta formal de esta invocación."""
    actual = informe.read_bytes() if informe.is_file() else None
    if actual == anterior:
        if not _dictamen_explicito(salida or ""):
            return ""
        informe.parent.mkdir(parents=True, exist_ok=True)
        informe.write_text(salida.strip() + "\n", encoding="utf-8")
    try:
        if informe.is_file():
            datos = frontmatter(ficha)
            avance = not completada_al_inicio or datos.get("status") != "completed"
            veredicto, _ = sellar_informe(
                root, informe, iid, None if avance else anterior, ronda=datos.get("suite_ronda")
            )
            if veredicto and avance:
                (copia,) = archivar_informe(root, informe, informe.read_bytes(), avance=True)
                _restaurar_informe(informe, anterior)
                print(f"[orquestar] {iid}: revisión de avance guardada en {copia}. Falta revisar la entrega.")
                return ""
            if veredicto:
                return veredicto
    except (OSError, ValueError, entrega.EntregaError):
        _conservar_pendiente(informe, anterior)
        raise
    _conservar_pendiente(informe, anterior)
    return ""


def _reabrir_por_rechazo(root, ficha, informe, motivo_humano):
    ruta = informe.relative_to(root).as_posix()
    if motivo_humano:
        intervencion._actualizar_estado_ficha(
            ficha, "blocked", "humano", f"Hades solicitó intervención humana en {ruta}."
        )
    else:
        intervencion._actualizar_estado_ficha(ficha, "in_progress", nota=f"Hades rechazó la entrega. Ver {ruta}.")


def agente(root: Path, rol: str, prompt: str, reintentos_arnes=None) -> int:
    """Invoca un rol (p. ej. hades) directamente desde CLI y registra sus métricas."""
    root = Path(root)
    paso = os.environ.get("ORQUESTAR_PASO", "manual")
    iid = os.environ.get("ORQUESTAR_ID", "")
    if not iid and (match := re.search(r"\b[TB]-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+\b", prompt)):
        iid = match[0]
    try:
        if iid or rol == "artemisa" and (root / "task_config.yaml").is_file():
            _comprobar_objetivo(root, iid)
        elif (root / ".git").exists():
            inventario.comprobar_principal(root)
    except (ValueError, OSError, entrega.EntregaError) as error:
        print(f"[orquestar] PARAR: {error}", file=sys.stderr)
        return 1
    excluir(root)
    mandato = construir_prompt_agente(root, rol, prompt)
    ficha = fichero_de(root, iid) if iid and not vkey(iid) else None
    informe = root / f"docs/review/code_reviews/{iid}-code-review.md" if ficha else None
    completada_al_inicio = rol == "hades" and frontmatter(ficha).get("status") == "completed"
    if ficha and rol == "artemisa":
        mandato += "\nDeja la implementación verificada y la revisión independiente pendiente. No edites dictámenes."
    veredicto = None
    try:
        protegidos = {}
        if informe:
            for ruta in (informe, informe.with_name(f"{iid}-replanteamiento.md")):
                entrega.comprobar_ruta(root, ruta)
                protegidos[ruta] = ruta.read_bytes() if ruta.is_file() else None
            if rol == "artemisa" and not motivo_revision(root, iid, ficha):
                raise ValueError(
                    f"{iid} ya tiene una revisión válida. Registra el trabajo adicional en una nueva ficha."
                )
        codigo, m, salida = _invocar_supervisado(
            root,
            rol,
            paso,
            iid,
            mandato,
            reintentos_arnes,
            informes=[(informe, protegidos[informe])] if informe and rol == "hades" else [],
        )
        for ruta, anterior in protegidos.items():
            entrega.comprobar_ruta(root, ruta)
            if ruta == informe and rol == "hades":
                if codigo or m.get("sin_cuota"):
                    _restaurar_informe(ruta, anterior)
                else:
                    veredicto = _dictamen_individual(
                        root, iid, ficha, ruta, anterior, salida, completada_al_inicio=completada_al_inicio
                    )
            elif (ruta.read_bytes() if ruta.is_file() else None) != anterior:
                _conservar_pendiente(ruta, anterior)
                print(f"[orquestar] {iid}: {rol} no puede sustituir {ruta.name}. Revisa la edición apartada.")
                codigo = 1
        if not ficha and rol == "hades" and not codigo and not m.get("sin_cuota"):
            veredicto, _ = declaracion(salida)
        if ficha and veredicto == "RECHAZADO" and frontmatter(ficha).get("status") == "completed":
            entrega.comprobar_ruta(root, ficha)
            motivo_humano = supervision.motivo_humano(0, informe.read_text(encoding="utf-8"))
            _reabrir_por_rechazo(root, ficha, informe, motivo_humano)
            print(f"[orquestar] {iid}: {motivo_humano or 'Corrige los hallazgos antes de volver a revisar.'}")
    except (OSError, ValueError, entrega.EntregaError) as error:
        print(f"[orquestar] PARAR: {error}", file=sys.stderr)
        return 1
    if not m.get("sin_cuota"):
        registrar(
            root,
            {
                **m,
                "tipo": "agente",
                "fecha": ahora(),
                "rol": rol,
                "paso": paso,
                "id": iid,
                "codigo": codigo,
                **({"veredicto": veredicto} if veredicto else {}),
            },
        )
    if salida:
        print(salida, flush=True)
    if ficha and frontmatter(ficha).get("status") == "completed" and (motivo := motivo_revision(root, iid, ficha)):
        print(
            f"[orquestar] {iid}: implementación completada, revisión pendiente ({motivo}). "
            "Comprueba los cambios locales y reanuda revisar-tarea con adevv orquestar."
        )
    return codigo


def _asegurar_revision_version(root: Path, version: str) -> Path:
    rev_path = root / f"docs/review/versions/{version}-revision.md"
    enlace = f"- [Revisión transversal]({version}-arquitectura.md)"
    if rev_path.is_file():
        # Los resúmenes antiguos anticipaban la aprobación. Conserva intactas las notas y los saltos de línea.
        anterior = f"- Revisión transversal aprobada en `docs/review/versions/{version}-arquitectura.md`."
        original = rev_path.read_bytes()
        patron = rb"(?m)^" + re.escape(anterior.encode()) + rb"(?=\r?$)"
        actualizado = re.sub(patron, enlace.encode(), original, count=1)
        if actualizado != original:
            rev_path.write_bytes(actualizado)
    else:
        rev_path.parent.mkdir(parents=True, exist_ok=True)
        cerrados = [
            f"- **{i['id']}**: {i['title']}"
            for i in backlog(root)
            if vkey(i["version"]) == vkey(version) and i["status"] == "completed"
        ]
        cuerpo = "\n".join(cerrados) or "- Sin tareas adicionales registradas."
        rev_path.write_text(
            f"# Revisión final {version}\n\n## Tareas completadas\n{cuerpo}\n\n## Validación funcional\n{enlace}\n",
            encoding="utf-8",
        )
    return rev_path


def _registrar_deuda_version(
    root: Path, version: str, arq_path: Path, hallazgos: list[dict]
) -> list[altas_backlog.Alta]:
    """Registra hallazgos con destino `registrar` como bugs en backlog sin versión."""
    if not hallazgos:
        return []
    rel_arq = arq_path.relative_to(root).as_posix()
    creados = []
    with altas_backlog.operacion(root) as altas:
        _, bugs_dir = backlog_dirs(root)
        titulos_existentes = {
            str(fm.get("title") or "").strip().lower()
            for f in bugs_dir.glob("*.md")
            if version in str((fm := frontmatter(f)).get("origen") or "")
            and git("cat-file", "-t", f"HEAD:{f.relative_to(root).as_posix()}", cwd=root) == "blob"
        }
        for h in hallazgos:
            titulo = str(h.get("titulo") or "Deuda técnica de revisión de versión").strip()
            if titulo.lower() in titulos_existentes:
                continue
            dif = "sencilla" if h.get("severidad") == "baja" else "media"
            titulo_yaml = titulo.replace('"', "'")
            detalle = h.get("detalle") or titulo
            cod = f" ({h['codigo']})" if h.get("codigo") else ""
            alta = altas.nueva(
                "bug",
                f'---\ntitle: "{titulo_yaml}"\nweight: 1500\ndificultad: {dif}\nversion: ""\n'
                f'origen: "revisar-version {version}{cod} ({rel_arq})"\n---\n\n'
                f"# {{{{ID}}}}: {titulo}\n\n"
                f"## 🎯 Descripción del Fallo\n{detalle}\n\n"
                f"## 📋 Evidencias\n- `{rel_arq}`{cod}\n",
            )
            titulos_existentes.add(titulo.lower())
            creados.append(alta)
    return creados


def _procesar_rechazo_version(root: Path, version: str, arq_path: Path) -> tuple[bool, str, list[altas_backlog.Alta]]:
    """Procesa un informe RECHAZADO de revisar-version: registra deuda, ignora descartes y detecta escalado humano."""
    texto = arq_path.read_text(encoding="utf-8", errors="replace") if arq_path.is_file() else ""
    hallazgos = extraer_hallazgos_version(texto)
    para_registrar = [h for h in hallazgos if h["accion"] == "registrar"]
    creados = _registrar_deuda_version(root, version, arq_path, para_registrar)
    humanos = [h for h in hallazgos if h["accion"] == "humano"]
    if humanos:
        resumen = "; ".join(h["titulo"] for h in humanos)
        return True, resumen, creados
    if pide_humano(texto):
        return True, f"Hades solicitó intervención humana en {arq_path.relative_to(root).as_posix()}.", creados
    return False, "", creados


def _confirmar_rechazo_version(root, version, rama, *, escalar=True):
    arq_path = root / f"docs/review/versions/{version}-arquitectura.md"
    try:
        hay_humano, resumen_humano, creados = _procesar_rechazo_version(root, version, arq_path)
    except (altas_backlog.AltaError, OSError) as exc:
        return f"Queda deuda por registrar tras revisar-version {version}: {exc}"
    if creados:
        print(f"[orquestar] revisar-version {version}: registrada deuda en {', '.join(map(str, creados))}.", flush=True)
    if hay_humano and escalar:
        qid = intervencion.solicitar(root, _proxy_motor(), version, resumen_humano, rama)
        return f"Pregunta humana registrada ({qid}) tras revisar-version {version}: {resumen_humano}"
    return ""


def _reabrir_correccion_documental(root, alta, texto):
    """Confirmar juntos la reapertura y el traslado de los dictámenes al historial."""
    ref = entrega.iniciar(root, alta.rama)
    entrega.comprobar_ruta(root, alta.ficha)
    anteriores = {alta.ficha: alta.ficha.read_bytes()}
    copias = []
    try:
        for tipo in ("code-review", "replanteamiento"):
            informe = root / f"docs/review/code_reviews/{alta.id}-{tipo}.md"
            entrega.comprobar_ruta(root, informe)
            if informe.is_file():
                anteriores[informe] = informe.read_bytes()
                copias.extend(archivar_informe(root, informe, anteriores[informe]))
                informe.unlink()
        alta.ficha.write_bytes(texto.encode("utf-8"))
        entrega.confirmar(
            root,
            ref,
            f"docs(plan): [{alta.id}] reabrir corrección documental",
            permitidas={*anteriores, *copias},
        )
    except (OSError, ValueError, entrega.EntregaError):
        entrega.verificar_referencia(root, ref)
        for ruta, contenido in anteriores.items():
            _restaurar_informe(ruta, contenido)
        for copia in copias:
            copia.unlink(missing_ok=True)
        raise


def _registrar_correcciones_documentales(revision, correcciones):
    root, version = revision.root, revision.version
    antes = {item["id"]: item for item in backlog(root)}
    pendientes = []
    try:
        with altas_backlog.operacion(root) as altas:
            for correccion in correcciones:
                documento = correccion["documento"]
                titulo = f"Actualizar la documentación de {documento}"
                version_ficha = "v" + ".".join(map(str, vkey(version)))
                detalle = (
                    f"## Cambio que afecta al documento\n\n{correccion['motivo']}\n\n"
                    f"## Resultado esperado\n\n{correccion['resultado']}\n"
                )
                borrador = (
                    f"---\ntitle: {json.dumps(titulo, ensure_ascii=False)}\ntype: funcional\ndificultad: sencilla\n"
                    f'version: "{version_ficha}"\nstatus: planned\norigen: revisión documental {version}\n'
                    f"huella_revision_documental: {revision.huella}\n"
                    f"---\n\n# {{{{ID}}}} · {titulo}\n\n{detalle}"
                )
                alta = altas.nueva(
                    "tarea", borrador, solicitud=revision_documental.clave_correccion(version, correccion)
                )
                anterior = antes.get(alta.id)
                if anterior is None or anterior["status"] in ("planned", "in_progress", "blocked"):
                    pendientes.append(alta.id)
                elif anterior["status"] == "completed":
                    fm = frontmatter(alta.ficha)
                    if fm.get("huella_revision_documental") != revision.huella:
                        texto = alta.ficha.read_text(encoding="utf-8")
                        cabecera, separador, cuerpo = texto.partition("\n---\n")
                        cabecera = re.sub(r"^status:.*$", "status: planned", cabecera, flags=re.M)
                        cabecera = re.sub(
                            r"^huella_revision_documental:.*$",
                            f"huella_revision_documental: {revision.huella}",
                            cabecera,
                            flags=re.M,
                        )
                        cabecera = re.sub(
                            r"^updated_at:.*$",
                            f"updated_at: {datetime.now().date().isoformat()}",
                            cabecera,
                            flags=re.M,
                        )
                        texto = (
                            cabecera
                            + separador
                            + cuerpo.rstrip()
                            + "\n\nAdevv reabre la corrección por revisión documental.\n\n"
                            + detalle
                        )
                        _reabrir_correccion_documental(root, alta, texto)
                        pendientes.append(alta.id)
    except altas_backlog.AltaError as exc:
        raise entrega.EntregaError(f"No se pudo registrar la corrección documental: {exc}") from exc
    if not pendientes:
        raise entrega.EntregaError(
            "Las correcciones registradas siguen pendientes de acreditarse en la revisión documental."
        )
    print(f"[orquestar] Correcciones documentales pendientes en {version}: {', '.join(pendientes)}.", flush=True)


@contextlib.contextmanager
def _directorio_revision(padre):
    """Comparte el intercambio con el revisor sin cambiar permisos del proyecto."""
    # En Windows, TemporaryDirectory usa 0700 y excluye al usuario del sandbox.
    # mkdir con el modo predeterminado hereda la ACL de la carpeta de trabajo.
    ruta = padre / f".adevv-revision-{uuid.uuid4().hex}"
    ruta.mkdir(mode=0o777 if os.name == "nt" else 0o700)
    try:
        yield ruta
    finally:
        shutil.rmtree(ruta)


def _revisar_documentacion(root, version, rama, reintentos):
    revision = revision_documental.consultar(root, version)
    if revision is None:
        return "OK"
    existente = revision.vigente()
    if existente is not None:
        if existente["correcciones"]:
            _registrar_correcciones_documentales(revision, existente["correcciones"])
        return "OK"

    ref = entrega.iniciar(root, rama)
    temporales = root / ".adevv-documentacion"
    entrega.comprobar_ruta(root, temporales / "cambios.patch")
    temporales.mkdir(exist_ok=True)
    with _directorio_revision(temporales) as temporal:
        entrada = temporal / "cambios.patch"
        informe = temporal / "documentacion.json"
        entrada.write_text(revision.resumen_cambios(), encoding="utf-8")
        instrucciones = (
            f"Revisa el impacto documental de {version} a partir de `{entrada.relative_to(root).as_posix()}`. "
            "Lee los manuales, tutoriales y guías que expliquen el comportamiento afectado aunque no se hayan "
            "editado. Consulta estos candidatos dentro del proyecto:\n"
            + "\n".join(f"- {ruta}" for ruta in revision.archivos)
            + f"\nEscribe el dictamen como JSON en `{informe.relative_to(root).as_posix()}`. "
            'Usa las claves "alcance" (resumen de lo comprobado), "revisados" (rutas leídas) y "correcciones" '
            '(una entrada por documento con "documento", "motivo" y "resultado"). '
            "Con documentación vigente, devuelve correcciones vacías. Usa exclusivamente la ruta del dictamen."
        )
        mandato = construir_prompt_agente(root, "hades", instrucciones)
        codigo, datos, _ = _invocar_supervisado(
            root, "hades", "revisar-documentacion", version, mandato, reintentos, ref=ref, informes=[(informe, None)]
        )
        entrega.verificar_referencia(root, ref)
        if datos.get("sin_cuota"):
            return "CUOTA"
        if codigo:
            return "FALLO"
        entrega.comprobar_ruta(root, informe)
        try:
            evidencia = revision.sellar(informe.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise entrega.EntregaError(f"Revisión documental incompleta para {version}: {exc}") from exc

    if huella_producto(root) != revision.huella:
        raise entrega.EntregaError(f"El producto cambió durante la revisión documental de {version}.")
    entrega.comprobar_ruta(root, revision.ruta)
    revision.ruta.parent.mkdir(parents=True, exist_ok=True)
    revision.ruta.write_text(json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    entrega.confirmar(root, ref, f"docs(review): revisar impacto documental de {version}", permitidas={revision.ruta})
    if evidencia["correcciones"]:
        _registrar_correcciones_documentales(revision, evidencia["correcciones"])
    return "OK"


def _dictamen_explicito(texto: str) -> bool:
    cabecera = texto.lstrip().partition("\n")[0].strip()
    return re.fullmatch(r"\*\*Veredicto:\*\*[ \t]+(?:APROBADO|RECHAZADO)", cabecera, re.I) is not None


def _ejecutar_revision_directa(
    root: Path, paso: str, arg: str | None, rama: str, reintentos_arnes=None, *, sesiones=None
) -> tuple[str, dict]:
    """Invoca directamente a Hades desde Python sin agente secretario intermedio."""
    ronda = ultima_reparacion(backlog(root), arg) if paso == "revisar-version" else None
    if paso == "revisar-plataforma":
        destino = root / "docs/requirements/platform_review.md"
        prompt = (
            "Aplica review-design y revisa `docs/requirements/platform_plan.md` "
            "frente a `docs/requirements/requirements.md`."
        )
        msg = "docs(review): registrar revision de plataforma de Hades"
    elif paso == "revisar-tarea":
        destino = root / f"docs/review/code_reviews/{arg}-code-review.md"
        ficha = fichero_de(root, arg)
        ronda = frontmatter(ficha).get("suite_ronda")
        rel_ficha = ficha.relative_to(root).as_posix() if ficha else arg
        prompt = f"Aplica review-code y revisa los cambios de `{arg}` (`{rel_ficha}`). "
        msg = f"docs(review): [{arg}] - registrar revision de codigo de Hades"
    else:  # revisar-version
        destino = root / f"docs/review/versions/{arg}-arquitectura.md"
        prompt = (
            f"Aplica review-code y revisa transversalmente `git diff main...{rama}` "
            "(solo duplicados entre tareas, incoherencias de capas o defectos reales)."
        )
        msg = f"docs(review): revisar-version {arg}"

    referencia = entrega.iniciar(root, rama) if (root / ".git").exists() else None
    entrega.comprobar_ruta(root, destino)
    bytes_antes = destino.read_bytes() if destino.is_file() else None
    requiere_dictamen_nuevo = (
        bytes_antes is not None and motivo_informe(destino, arquitectura=paso == "revisar-version") == ""
    )
    with contextlib.ExitStack() as pila:
        destino_nuevo = destino
        if requiere_dictamen_nuevo:
            temporal = pila.enter_context(_directorio_revision(destino.parent))
            destino_nuevo = temporal / destino.name
        mandato = construir_prompt_agente(
            root,
            "hades",
            f"{prompt.rstrip()} Escribe el informe en `{destino_nuevo.relative_to(root).as_posix()}` "
            "empezando con `**Veredicto:** APROBADO` o `**Veredicto:** RECHAZADO`.",
        )
        informes = [(destino, bytes_antes)]
        if destino_nuevo != destino:
            informes.append((destino_nuevo, None))
        resumen = (
            f"Retoma tu revisión independiente de {arg}; comprueba los cambios de esta ronda frente a los hallazgos "
            f"anteriores y la ficha. Si existe el informe {arg}-replanteamiento.md, consulta la decisión independiente. "
            "No reabras hallazgos ya resueltos sin nueva evidencia. "
            f"Escribe el dictamen actual en `{destino_nuevo.relative_to(root).as_posix()}` con "
            "**Veredicto:** APROBADO o RECHAZADO. No edites código ni escribas en Git."
        )
        codigo, m, salida = _invocar_supervisado(
            root,
            "hades",
            paso,
            arg or "",
            mandato,
            reintentos_arnes,
            ref=referencia,
            informes=informes,
            sesiones=sesiones,
            prompt_reanudacion=resumen,
        )
        if referencia:
            entrega.verificar_referencia(root, referencia)
        entrega.comprobar_ruta(root, destino)
        entrega.comprobar_ruta(root, destino_nuevo)
        archivo_cambio = destino_nuevo.is_file() and destino_nuevo.read_bytes() != bytes_antes
        if destino_nuevo != destino:
            _restaurar_informe(destino, bytes_antes)
        if destino_nuevo != destino and destino_nuevo.is_file():
            informe_nuevo = destino_nuevo.read_text(encoding="utf-8", errors="replace")
            archivo_cambio = codigo == 0 and not m.get("sin_cuota") and _dictamen_explicito(informe_nuevo)
            if archivo_cambio:
                destino.write_text(informe_nuevo, encoding="utf-8")
    m["codigo"] = codigo
    m["cola_salida"] = (salida or "").strip()[-500:]
    if codigo != 0 or m.get("sin_cuota"):
        _restaurar_informe(destino, bytes_antes)
        archivo_cambio = False
    if m.get("sin_cuota"):
        return "CUOTA", m

    if requiere_dictamen_nuevo:
        dictamen_salida = codigo == 0 and _dictamen_explicito(salida or "")
    else:
        dictamen_salida = codigo == 0 and bool(salida and declaracion(salida)[0])
    if not archivo_cambio:
        if dictamen_salida:
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(salida.strip() + "\n", encoding="utf-8")
            archivo_cambio = True
        else:
            _restaurar_informe(destino, bytes_antes)
            registrar(
                root,
                {
                    **m,
                    "tipo": "agente",
                    "fecha": ahora(),
                    "rol": "hades",
                    "paso": paso,
                    "id": arg or "",
                    "rama": rama,
                    "codigo": codigo,
                },
            )
            return "SIN_PROGRESO", m

    try:
        veredicto, historico = sellar_informe(
            root,
            destino,
            arg if paso == "revisar-tarea" else None,
            bytes_antes,
            ronda=ronda,
            commit=referencia[1] if referencia else None,
            arquitectura=paso == "revisar-version",
        )
        if not veredicto:
            _restaurar_informe(destino, bytes_antes)
        else:
            permitidas = {destino, *historico}
            if paso == "revisar-version" and arg:
                entrega.comprobar_ruta(root, root / f"docs/review/versions/{arg}-revision.md")
                permitidas.add(_asegurar_revision_version(root, str(arg)))
            if referencia:
                entrega.confirmar(root, referencia, msg, permitidas=permitidas)
    except (OSError, ValueError, entrega.EntregaError):
        if (
            referencia
            and git("rev-parse", "HEAD", cwd=root) == referencia[1]
            and git("branch", "--show-current", cwd=root) == referencia[0]
        ):
            entrega.comprobar_ruta(root, destino)
            if destino.is_file() and destino.read_bytes() != bytes_antes:
                _conservar_pendiente(destino, bytes_antes)
        raise
    registrar(
        root,
        {
            **m,
            "tipo": "agente",
            "fecha": ahora(),
            "rol": "hades",
            "paso": paso,
            "id": arg or "",
            "rama": rama,
            "codigo": codigo,
            **({"veredicto": veredicto} if veredicto else {}),
        },
    )
    if veredicto == "APROBADO":
        return "OK", m
    if veredicto == "RECHAZADO":
        return "RECHAZADO", m
    return "SIN_PROGRESO", m


def _exencion_revision(root, ficha, fm, cambios, criticas_iniciales):
    """Solo eximir entregas completas bajo las mismas reglas de principio a fin."""
    iid = fm["id"]
    informe = root / f"docs/review/code_reviews/{iid}-code-review.md"
    rutas = cambios.keys() - {ficha.relative_to(root).as_posix()}
    if (
        criticas_iniciales is None
        or fm["status"] != "completed"
        or fm.get("suite_huella_fallo")
        or not rutas
        or informe.exists()
        or informe.relative_to(root).as_posix() in cambios
        or criticas_iniciales != contexto_ejecucion.superficies_criticas(root)
        or contexto_ejecucion.toca_superficie_critica(root, rutas)
        or intervencion.respuestas_para(root, iid)
    ):
        return None
    for ruta in rutas:
        entrega.comprobar_ruta(root, root / ruta)
    entrega.comprobar_ruta(root, informe)
    informe.parent.mkdir(parents=True, exist_ok=True)
    with informe.open("x", encoding="utf-8") as archivo:
        archivo.write("**Veredicto:** N/A\nMotivo: entrega fuera de superficies críticas.\n")
    sellar_informe(root, informe, iid, None)
    return informe


def _ejecutar_paso(root, rol, paso, arg, rama, prompt, docs, reintentos_arnes=None, *, sesiones=None):
    """El agente edita. El padre valida la entrega y se ocupa de Git."""
    semilla = root / docs / "requirements.md" if paso == "ciclo-requisitos" else None
    ref = entrega.iniciar(root, rama, semilla=semilla) if (root / ".git").exists() else None
    ficha = fichero_de(root, arg) if paso in ("task-dev", "bug-fix") else None
    protegidas = (*backlog_dirs(root), root / "docs/review") if paso in perfiles.DESARROLLO else ()
    criticas_iniciales = None
    if ficha:
        entrega.comprobar_ruta(root, ficha)
        # Al retomar trabajo, el árbol limpio solo acredita los cambios del último paso.
        if frontmatter(ficha).get("status") == "planned":
            criticas_iniciales = contexto_ejecucion.superficies_criticas(root)
    elif paso in ("task-dev", "bug-fix"):
        raise entrega.EntregaError(f"No se encontró la ficha {arg}")
    resumen = (
        f"Retoma la ficha {arg} en el paso {paso}. Lee la ficha y el último dictamen de Hades; "
        "si hay un informe de replanteamiento, aplica su decisión concreta. Corrige lo pendiente, "
        "aprovecha las pruebas válidas y verifica el resultado real. Deja las ediciones sin preparar y "
        "la ficha cerrada si corresponde; no cambies de rama ni escribas en Git."
    )
    codigo, m, salida = _invocar_supervisado(
        root,
        rol,
        paso,
        arg or "",
        prompt,
        reintentos_arnes,
        ref=ref,
        sesiones=sesiones,
        prompt_reanudacion=resumen,
    )
    if not ref:
        return codigo, m, salida
    entrega.verificar_referencia(root, ref)
    exencion = None
    try:
        if paso == "start-version" and codigo == 0 and not m.get("sin_cuota"):
            config_version = root / "task_config.yaml"
            entrega.comprobar_ruta(root, config_version)
            cfg = yaml_lite.load_yaml(config_version) if config_version.is_file() else {}
            if vkey(((cfg or {}).get("project") or {}).get("version")) != vkey(arg):
                raise entrega.EntregaError(f"El manifiesto no coincide con {arg}")
            ref = entrega.abrir_rama(root, ref, arg)
        cambios = entrega.cambios(root)
        if not cambios and not (ficha and frontmatter(ficha).get("status") == "completed"):
            return codigo, m, salida
        if codigo and m.get("decision") == "parar":
            if ficha:
                entrega.comprobar_ruta(root, ficha)
                if frontmatter(ficha).get("status") == "completed":
                    intervencion._actualizar_estado_ficha(
                        ficha, "in_progress", nota="El agente se detuvo sin completar la entrega."
                    )
            return codigo, m, salida
        if codigo or m.get("sin_cuota"):
            raise entrega.EntregaError(f"El arnés falló con cambios pendientes (código {codigo}). {salida[-300:]}")
        if semilla and not (semilla.parent / "req_analysis.md").is_file():
            raise entrega.EntregaError("Falta el análisis de requisitos del paso")
        asunto = paso
        if ficha:
            entrega.comprobar_ruta(root, ficha)
            fm = frontmatter(ficha)
            if fm.get("id") != arg or fm.get("status") not in ("completed", "blocked"):
                raise entrega.EntregaError(f"Entrega incompleta de {arg}")
            try:
                activa = inventario.comprobar_rama(rama, inventario.configuracion(root))
                inventario.comprobar_ficha(arg, fm, activa)
            except ValueError as error:
                raise entrega.EntregaError(str(error)) from error
            asunto = str(fm.get("title") or paso).splitlines()[0]
        tipo = {"task-dev": "feat", "bug-fix": "fix", "resolver-version": "fix", "start-version": "chore"}.get(
            paso, "docs"
        )
        mensaje = f"{tipo}(orquestar): " + (f"[{arg}] - " if arg else "") + asunto
        if ficha:
            exencion = _exencion_revision(root, ficha, fm, cambios, criticas_iniciales)
        if exencion:
            permitidas = {root / ruta for ruta in cambios if not (root / ruta).is_relative_to(root / "docs/review")}
            sha = entrega.confirmar(
                root, ref, mensaje, permitidas={*permitidas, ficha, exencion}, ficha=ficha, carpetas=protegidas[:-1]
            )
        else:
            sha = entrega.confirmar(root, ref, mensaje, ficha=ficha, carpetas=protegidas)
        if sha:
            m["commit"] = sha
            print(f"[orquestar] {paso} {arg or ''}: commit local {sha[:12]}", flush=True)
    except (OSError, ValueError, entrega.EntregaError):
        if (
            ficha
            and git("rev-parse", "HEAD", cwd=root) == ref[1]
            and git("branch", "--show-current", cwd=root) == ref[0]
        ):
            entrega.comprobar_ruta(root, ficha)
            if exencion:
                _conservar_pendiente(exencion, None)
            if frontmatter(ficha).get("status") == "completed":
                intervencion._actualizar_estado_ficha(
                    ficha, "in_progress", nota="Falló la validación o confirmación de la entrega."
                )
        raise
    return codigo, m, salida


# ------------------------------------------------------------------ Telegram y buzón


class Credenciales(tuple):
    origen = "proyecto"


def credenciales(root: Path) -> Credenciales:
    env_file = Path(root) / ".env"
    local = {}
    if env_file.is_file():
        for l in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            l = l.strip()
            if l and not l.startswith("#") and "=" in l:
                k, v = l.split("=", 1)
                local[k.strip()] = v.strip().strip('"').strip("'")
    tok = local.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    ids_raw = local.get("TELEGRAM_ALLOWED_USER_IDS") or os.environ.get("TELEGRAM_ALLOWED_USER_IDS", "")
    ids = [x.strip() for x in ids_raw.split(",") if x.strip()]
    res = Credenciales((tok, ids))
    res.origen = "proyecto" if "TELEGRAM_BOT_TOKEN" in local else "entorno"
    return res


def firmar(texto: str, extra: str = "") -> str:
    sufijo = f" · {extra}" if extra else ""
    return f"{texto.strip()}\n— adevv{sufijo}"


def enviar(token: str, chat_id, texto: str, markdown: bool = False) -> bool:
    if not token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": str(chat_id), "text": texto[:4000]}
    if markdown:
        payload["parse_mode"] = "Markdown"
    try:
        datos = urllib.parse.urlencode(payload).encode("utf-8")
        with urllib.request.urlopen(url, data=datos, timeout=10):
            return True
    except Exception:
        if markdown:
            return enviar(token, chat_id, texto, markdown=False)
        return False


def avisar(root: Path, evento: str, mensaje: str) -> None:
    cfg_tg = config(root).get("telegram")
    if cfg_tg is False:
        return
    if isinstance(cfg_tg, dict) and isinstance(cfg_tg.get("eventos"), list) and evento not in cfg_tg["eventos"]:
        return
    tok, ids = credenciales(root)
    if tok and ids:
        for uid in ids:
            enviar(tok, uid, firmar(f"[{Path(root).name}] {mensaje}"))


def _comunicar(root, evento, mensaje):
    print(f"[orquestar] {mensaje}", flush=True)
    try:
        if os.environ.get("ORQUESTAR_PASO"):
            # El agente aislado no tiene red. El motor reenvía el aviso al terminar la invocación.
            registrar(root, {"tipo": "aviso", "fecha": ahora(), "evento": evento, "mensaje": mensaje})
        else:
            avisar(root, evento, mensaje)
    except (OSError, ValueError) as error:
        print(f"[orquestar] Aviso disponible solo en la salida local. {error}", flush=True)


def _comunicar_avisos(root, inicio):
    try:
        with (root / METRICAS).open("rb") as archivo:
            archivo.seek(inicio)
            for _, fila, _ in registro_metricas.analizar(archivo.read()):
                if (
                    fila
                    and fila.get("tipo") == "aviso"
                    and fila.get("evento") in ("aviso", "bloqueo")
                    and isinstance(fila.get("mensaje"), str)
                ):
                    _comunicar(root, fila["evento"], fila["mensaje"])
    except FileNotFoundError:
        pass
    except OSError as error:
        print(f"[orquestar] No se pudieron comunicar los avisos. {error}", flush=True)


def pedir_aprobacion(root, iid, accion, decision=None, *, renovar=False):
    fila, nueva = intervencion.aprobacion(root, iid, accion, decision, renovar=renovar)
    mensaje = intervencion.resultado(fila)
    if nueva:
        _comunicar(root, "bloqueo", mensaje)
    else:
        print(f"[orquestar] {mensaje}", flush=True)
    return fila.get("respuesta") == "sí"


def _candado_buzon(root):
    return registro_metricas.bloqueo_archivo(altas_backlog.git_comun(root) / "adevv-buzon.lock")


def apuntar(root: Path, tipo: str, titulo: str, usuario: str, perfil: dict | None = None) -> str:
    root = Path(root)
    try:
        inventario.comprobar_principal(root)
    except ValueError as error:
        raise altas_backlog.AltaError(str(error)) from error
    excluir(root)
    rama = git("branch", "--show-current", cwd=root)
    if not rama:
        raise altas_backlog.AltaError("El alta requiere una rama activa.")
    solicitud = uuid.uuid4().hex
    fila = {
        "fecha": ahora(),
        "tipo": tipo,
        "titulo": titulo.strip(),
        "usuario": str(usuario),
        "solicitud": solicitud,
        "rama": rama,
    }
    if perfil:
        fila["perfil"] = perfil
    with _candado_buzon(root), (root / BUZON).open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    return solicitud


def ingerir(root: Path):
    """Retira del buzón solo las solicitudes con un commit verificado."""
    root = Path(root)
    buzon = root / BUZON
    if not buzon.is_file():
        return {}, {}
    hechos, errores = {}, {}
    with _candado_buzon(root):
        if not buzon.is_file():
            return hechos, errores
        lineas = [linea for linea in buzon.read_text(encoding="utf-8").splitlines() if linea.strip()]
        pendientes = []
        with altas_backlog.operacion(root) as altas:
            for linea in lineas:
                d = json.loads(linea)
                # También permite reintentar las solicitudes escritas por versiones anteriores.
                solicitud = d.get("solicitud") or hashlib.sha256(linea.encode("utf-8")).hexdigest()
                try:
                    if d.get("rama", altas.rama) != altas.rama:
                        raise altas_backlog.AltaError(f"La solicitud está pendiente en la rama {d['rama']}.")
                    titulo = d["titulo"].replace('"', "'")
                    perfil = f"perfil: {json.dumps(d['perfil'])}\n" if d.get("perfil") else ""
                    alta = altas.nueva(
                        "bug" if d.get("tipo") == "bug" else "tarea",
                        f'---\ntitle: "{titulo}"\n{perfil}version: ""\n---\n\n# {{{{ID}}}}: {d["titulo"]}\n',
                        solicitud=solicitud,
                    )
                except (altas_backlog.AltaError, OSError) as error:
                    pendientes.append(linea)
                    errores[solicitud] = str(error)
                else:
                    hechos[solicitud] = (alta, d["titulo"], str(d.get("usuario", "")))
        if pendientes:
            temporal = tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=root, prefix=BUZON + ".", delete=False
            )
            ruta_temporal = Path(temporal.name)
            try:
                with temporal:
                    temporal.write("\n".join(pendientes) + "\n")
                ruta_temporal.replace(buzon)
            finally:
                ruta_temporal.unlink(missing_ok=True)
        else:
            buzon.unlink()
    return hechos, errores


def mensaje_alta(alta, titulo):
    return f"Registrada {alta}: {titulo} (backlog, sin versión)."


def notificar_altas(root, hechos):
    if not hechos:
        return
    token, autorizados = credenciales(root)
    for alta, titulo, usuario in hechos.values():
        mensaje = mensaje_alta(alta, titulo)
        print(f"[orquestar] {mensaje}", flush=True)
        if token and usuario in autorizados:
            enviar(token, usuario, firmar(mensaje))


def _proxy_motor():
    return SimpleNamespace(fichero_de=fichero_de, frontmatter=frontmatter, consumo_cuotas=consumo_cuotas, vkey=vkey)


def responder_pregunta(root: Path, usuario: str, argumento: str, autorizados=None) -> str:
    qid, _, texto = (argumento or "").strip().partition(" ")
    _, mensaje = _responder(root, usuario, qid, texto)
    return mensaje


def _responder(root: Path, usuario: str, qid: str, texto: str) -> tuple[bool, str]:
    def confirmar(ficha):
        ruta = str(ficha.relative_to(root))
        subprocess.run(["git", "add", "--", ruta], cwd=root, env=_git_env(), check=False)
        subprocess.run(
            ["git", "commit", "--only", "-qm", f"docs(plan): responder {qid}", "--", ruta],
            cwd=root,
            env=_git_env(),
            check=False,
        )

    return intervencion.responder(Path(root), _proxy_motor(), qid, texto, usuario=str(usuario), al_reactivar=confirmar)


def cargar_cierre_version():
    ruta = Path(__file__).resolve().parents[1] / "telegram_gateway" / "cierre_version.py"
    spec = importlib.util.spec_from_file_location("cierre_version", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def leer_espera(root: Path) -> tuple[datetime | None, str]:
    p = Path(root) / ESPERA
    if not p.is_file():
        return None, ""
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return fecha_estado(d["hasta"]), d.get("motivo", "cuota")
    except Exception:
        return None, ""


def _estado_visible(root, docs):
    paso = estado(root, docs)
    if paso[:2] == ("PASO", "start-version"):
        motivo = intervencion.estado_apertura(root, paso[2])
        if motivo:
            return ("PARAR", motivo)
    return paso


def parte(root: Path, docs: str = "docs/requirements") -> str:
    """Resumen breve para CLI y Telegram (/estado)."""
    root = Path(root)
    hasta, motivo = leer_espera(root)
    vivo = pid_vivo(root)
    huerfano = None if vivo else pid_huerfano(root)
    if vivo and hasta and hasta > fecha_estado(ahora()):
        marcha = f"esperando ({motivo}) hasta {hasta:%H:%M}"
    elif vivo:
        marcha = "en marcha"
    elif huerfano:
        marcha = f"caído (pid {huerfano} terminó inesperadamente)"
    else:
        marcha = "parado"
    e = _estado_visible(root, docs)
    lineas = [f"*{root.name}* · bucle {marcha}", f"*Fase:* {e[0]} " + " ".join(str(x) for x in e[1:3] if x)]
    if e[0] == "PASO" and e[1] == "revisar-tarea":
        diag = diagnostico_revision(root, e[2], fichero_de(root, e[2]), backlog_dirs(root))
        if diag:
            lineas.append(diag)
    try:
        items = backlog(root)
    except (ValueError, OSError, entrega.EntregaError):
        return "\n".join(lineas)
    abiertas = sorted({vkey(i["version"]) for i in items if vkey(i["version"]) and i["status"] not in CERRADO})
    for vk in abiertas[:1]:
        suyas = [
            i for i in items if vkey(i["version"]) == vk and i["status"] not in {"cancelled", "superseded", "rejected"}
        ]
        v = max((i["version"] for i in suyas if i.get("version")), key=len, default=f"v{vk[0]}.{vk[1]}")
        tareas = [i for i in suyas if i["paso"] == "task-dev"]
        bugs = [i for i in suyas if i["paso"] == "bug-fix"]
        ct = lambda *s: [i["id"] for i in tareas if i["status"] in s]
        cb = lambda *s: [i["id"] for i in bugs if i["status"] in s]
        ca = lambda *s: [i["id"] for i in suyas if i["status"] in s]
        lineas.append(
            f"*{v}:* {len(ct('completed'))}/{len(tareas)} tareas cerradas, "
            f"{len(cb('completed'))}/{len(bugs)} bugs cerrados"
            + (f" · en curso {', '.join(ca('in_progress'))}" if ca("in_progress") else "")
            + (f" · bloqueadas {', '.join(ca('blocked'))}" if ca("blocked") else "")
        )
    sin_version = [i for i in items if not vkey(i["version"]) and i["status"] not in FUERA]
    lineas.append(f"*Backlog sin versión:* {len(sin_version)}")
    if (root / BUZON).is_file():
        pend = sum(1 for l in (root / BUZON).read_text(encoding="utf-8").splitlines() if l.strip())
        if pend:
            lineas.append(f"*Por registrar:* {pend}")
    return "\n".join(lineas)


# ------------------------------------------------------------------ validación de arranque y bucle


def validar_lanzamiento_bucle(root: Path, docs: str = "docs/requirements") -> None:
    root = Path(root).resolve()
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=root,
            env=_git_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if r.returncode == 0 and r.stdout.strip():
            top = Path(r.stdout.strip()).resolve()
            if not os.path.samefile(top, root):
                sys.exit(f"Estás en una subcarpeta de {top}: lanza /orquestar desde la raíz.")
    except OSError:
        pass

    if (root / ".git").exists():
        try:
            inventario.comprobar_principal(root)
        except (ValueError, entrega.EntregaError) as error:
            sys.exit(str(error))
    if not (root / "task_config.yaml").is_file():
        reqs = root / docs / "requirements.md"
        if not es_carpeta_personal(root) and not es_raiz_de_unidad(root) and reqs.is_file():
            norm = unicodedata.normalize("NFD", root.name)
            letras = "".join(c for c in norm if unicodedata.category(c) != "Mn" and c.isalpha()).upper()
            prefijo = letras[:3] if len(letras) >= 3 else "PRJ"
            entrega.comprobar_ruta(root, reqs)
            entrega.comprobar_ruta(root, root / ".gitignore")
            if not (root / ".git").exists():
                subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, env=_git_env(), check=True)
            elif entrega.cambios(root):
                sys.exit("Hay cambios previos. Revisa git status antes de iniciar el proyecto.")
            (root / "task_config.yaml").write_text(
                f'project:\n  name: {root.name}\n  prefix: "{prefijo}"\n  version: "v0.0.0"\n\n'
                f"levels:\n  master:\n    path: docs/plan/\n    folders:\n      tasks: tasks/\n      bugs: bugs/\n"
                f'    tasks: tasks/\n    bugs: bugs/\n    id_prefix: "{prefijo}"\n',
                encoding="utf-8",
            )
            gi = root / ".gitignore"
            if not gi.exists():
                gi.write_text(
                    "orquestar.log\norquestar.pid\norquestar.parar\norquestar.espera\n"
                    "orquestar_metricas.jsonl\norquestar_evidencias.jsonl\norquestar_buzon.jsonl*\n"
                    ".env\n__pycache__/\n",
                    encoding="utf-8",
                )
            subprocess.run(["git", "add", "task_config.yaml", ".gitignore"], cwd=root, env=_git_env(), check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Adevv",
                    "-c",
                    "user.email=adevv@local",
                    "commit",
                    "--only",
                    "-qm",
                    "chore: inicializar proyecto",
                    "--",
                    "task_config.yaml",
                    ".gitignore",
                ],
                cwd=root,
                env=_git_env(),
                check=True,
            )
            print(f"[orquestar] inicializado repositorio Git y task_config.yaml (prefijo: {prefijo})", flush=True)

    cfg = config(root)
    for rol_k, rol_v in cfg.items():
        if isinstance(rol_v, dict) and "instructions" in rol_v:
            inst = rol_v["instructions"]
            p_inst = Path(inst) if Path(inst).is_absolute() else root / inst
            if not p_inst.exists():
                sys.exit(f"orchestration.json: {rol_k}.instructions apunta a {inst}, que no existe.")

    if not es_repositorio_fuente_adevv(root):
        gm = root / ".gitmodules"
        usa_agents = (root / ".agents").exists() or (
            gm.is_file() and ".agents" in gm.read_text(encoding="utf-8", errors="replace")
        )
        if usa_agents:
            sys.exit("Este proyecto aún usa el submódulo .agents: sigue los pasos de migración del README.")

    version_dir = get_active_version_dir()
    nombres_dist = set()
    if (version_dir / "skills").is_dir():
        nombres_dist.update(
            d.name for d in (version_dir / "skills").iterdir() if d.is_dir() and not d.name.startswith(".")
        )
    if (version_dir / "agents").is_dir():
        nombres_dist.update(
            f.stem for f in (version_dir / "agents").rglob("*") if f.is_file() and f.suffix in (".md", ".toml")
        )
    if (version_dir / "workflows").is_dir():
        nombres_dist.update(f.stem for f in (version_dir / "workflows").iterdir() if f.is_file() and f.suffix == ".md")
    if "telegram_gateway" in nombres_dist:
        nombres_dist.add("telegram-gateway")

    ocultan = []
    for c_dir, es_dir in (
        (root / ".claude" / "skills", True),
        (root / ".claude" / "agents", False),
        (root / ".codex" / "skills", True),
        (root / ".codex" / "agents", False),
        (root / ".agent" / "skills", True),
        (root / ".agent" / "workflows", False),
    ):
        if c_dir.exists():
            for item in c_dir.iterdir():
                if (item.name if es_dir else item.stem) in nombres_dist:
                    ocultan.append(os.path.relpath(item, root).replace("\\", "/"))
    if ocultan:
        sys.exit(
            f"Este proyecto tiene skills, agentes o workflows propios que ocultan los de Adevv: {', '.join(sorted(ocultan))}. Bórralos o renómbralos."
        )


def en_fondo(root: Path, argumentos: list[str] | None = None) -> int:
    root = Path(root).resolve()
    validar_lanzamiento_bucle(root)
    vivo = pid_vivo(root)
    if vivo:
        sys.exit(f"Ya hay un bucle en marcha (pid {vivo}).")
    excluir(root)
    (root / PARADA).unlink(missing_ok=True)
    args_extra = [a for a in (argumentos or []) if a != "--fondo"]
    opciones = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    with (root / LOG).open("a", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [sys.executable, "-u", str(Path(__file__).resolve()), *args_extra],
            cwd=str(root),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            **opciones,
        )
    escribir_pid(root, proc.pid)
    print(f"[orquestar] lanzado en segundo plano (pid {proc.pid}); salida en {LOG}", flush=True)
    return 0


def _dormir_con_espera(root: Path, segundos: int, motivo: str) -> bool:
    if segundos <= 0:
        return not (root / PARADA).exists()
    proximo = fecha_estado(ahora()) + timedelta(seconds=segundos)
    (root / ESPERA).write_text(json.dumps({"hasta": proximo.isoformat(), "motivo": motivo}), encoding="utf-8")
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        if (root / PARADA).exists():
            break
        time.sleep(min(5.0, max(0.05, fin - time.monotonic())))
    (root / ESPERA).unlink(missing_ok=True)
    return not (root / PARADA).exists()


def _esperar_cuota_si_procede(root: Path, espera_max: int) -> bool:
    _, bloqueos = consumo_cuotas(root)
    if not bloqueos or espera_max <= 0:
        return False
    proximo = min(bloqueos.values())
    segundos = max(1, int((proximo - fecha_estado(ahora())).total_seconds()))
    if segundos > espera_max:
        return False
    print(f"[orquestar] esperando cuota {segundos}s (hasta {proximo:%H:%M})...", flush=True)
    return _dormir_con_espera(root, segundos, "cuota")


def _comando_suite_version(root: Path, test_cli: str | None) -> str:
    if test_cli:
        return test_cli
    cfg_path = root / "task_config.yaml"
    cfg = (yaml_lite.load_yaml(cfg_path) or {}) if cfg_path.is_file() else {}
    return str(((cfg.get("validation") or {}).get("command") or "")).strip()


def _siguiente_dificultad(actual: str) -> str | None:
    """Devuelve el siguiente nivel de dificultad (`sencilla` -> `media` -> `dificil`) o None si ya es máximo."""
    niveles = perfiles.NIVELES
    try:
        idx = niveles.index(actual)
    except ValueError:
        idx = 1
    return niveles[idx + 1] if idx + 1 < len(niveles) else None


def _registrar_fallo_suite(root: Path, version: str, comando: str, codigo: int, huella: str, salida: str) -> str:
    """Registra o reabre la recuperación de una suite y devuelve el motivo si debe detenerse."""
    with altas_backlog.operacion(root) as altas:
        return _persistir_fallo_suite(root, altas, version, comando, codigo, huella, salida)


def _persistir_fallo_suite(root, altas, version, comando, codigo, huella, salida):
    clave = hashlib.sha256(comando.encode("utf-8")).hexdigest()
    _, bugs_dir = backlog_dirs(root)
    vk = vkey(version)
    fichas = [(f, frontmatter(f)) for f in sorted(bugs_dir.glob("*.md"))]
    ficha, fm = next(
        (
            (f, datos)
            for f, datos in fichas
            if str(datos.get("suite_cierre")).lower() == "true"
            and datos.get("suite_clave") == clave
            and vkey(datos.get("version")) == vk
        ),
        (None, {}),
    )
    hoy = datetime.now().date().isoformat()
    if ficha is None:
        iid = "{{ID}}"
        titulo = "La suite falla al cerrar la versión"
        texto = (
            f'---\ntitle: "{titulo}"\ntype: bug\nweight: 10\nversion: "{version}"\n'
            f"created_at: {hoy}\nsuite_cierre: true\nsuite_clave: {clave}\n---\n\n# {iid}: {titulo}\n\n"
            "Ejecutar el comando indicado en la evidencia desde la raíz del proyecto. "
            "La suite debe pasar antes de revisar o cerrar la versión.\n"
        )
    else:
        iid = str(fm["id"])
        texto = ficha.read_text(encoding="utf-8")

    status_anterior = fm.get("status")
    if status_anterior in {"blocked", "cancelled", "rejected", "superseded"}:
        return f"{iid}: la suite de cierre sigue en rojo (código {codigo}); el bug está en {status_anterior}."

    dificultad = fm.get("dificultad") or "media"
    intentos = int(fm.get("suite_intentos") or 0) if fm.get("suite_dificultad") == dificultad else 0
    intentos += status_anterior == "completed"
    bloqueado = False
    if intentos >= INTENTOS_SUITE_POR_DIFICULTAD:
        siguiente_nivel = _siguiente_dificultad(dificultad)
        if siguiente_nivel:
            print(f"[orquestar] {iid}: escalando dificultad {dificultad} -> {siguiente_nivel}.", flush=True)
            dificultad, intentos = siguiente_nivel, 0
        else:
            bloqueado = True

    campos = {
        "status": "blocked" if bloqueado else "planned",
        "dificultad": dificultad,
        "updated_at": hoy,
        "suite_dificultad": dificultad,
        "suite_intentos": intentos,
        "suite_huella_fallo": huella,
        "suite_ronda": datetime.now().isoformat(timespec="microseconds"),
    }
    cabecera, separador, cuerpo = texto.partition("\n---\n")
    lineas = [linea for linea in cabecera.splitlines() if linea.partition(":")[0] not in campos]
    lineas.extend(f"{campo}: {valor}" for campo, valor in campos.items())
    inicio = "<!-- adevv:suite-cierre:inicio -->"
    fin = "<!-- adevv:suite-cierre:fin -->"
    cuerpo = re.sub(rf"^{inicio}\n.*?^{fin}\n?", "", cuerpo, flags=re.M | re.S)
    comando_md = "\n".join(f"    {linea}" for linea in comando.splitlines())
    detalle = "\n".join(f"    {linea}" for linea in (salida or "(sin salida)").splitlines())
    evidencia = (
        f"\n\n{inicio}\n## Último fallo de suite\n\nComando:\n\n{comando_md}\n\n"
        f"Código: {codigo}. Huella del producto: `{huella}`.\n\n{detalle}\n\n{fin}\n"
    )
    registro = f"\n\nAdevv · estado `{campos['status']}`, dificultad `{dificultad}` por fallo de la suite de cierre (código {codigo})."
    contenido = "\n".join(lineas) + separador + cuerpo.rstrip() + registro + evidencia
    if ficha is None:
        alta = altas.nueva("bug", contenido)
    else:
        alta = altas.actualizar(ficha, iid, contenido, f"docs(plan): [{iid}] - registrar fallo de suite de cierre")
    iid = alta.id

    if bloqueado:
        return f"{iid}: suite de cierre en rojo tras {intentos} intentos en {dificultad} (código {codigo}). {salida[-500:]}"
    print(
        f"[orquestar] {alta}: suite roja registrada para {version} ({intentos} intentos en {dificultad}).", flush=True
    )
    return ""


def _evidencia_actual_verde(root: Path, huella: str, iid: str) -> bool:
    """No aceptar por arbitraje una huella sin comprobaciones verdes o con una en rojo."""
    ultimas = {}
    for _, fila, _ in registro_metricas.analizar(registro_metricas.instantanea(root / EVIDENCIAS)):
        if fila and fila.get("huella") == huella and fila.get("comando"):
            ultimas[fila["comando"]] = fila.get("codigo")
    if not ultimas or any(codigo != 0 for codigo in ultimas.values()):
        return False
    # La evidencia de cualquier otra ficha no acredita esta entrega. Solo se consulta al arbitrar.
    return any(
        fila
        and fila.get("tipo") == "verificacion"
        and fila.get("id") == iid
        and fila.get("arbol") == huella
        and fila.get("codigo") == 0
        and ultimas.get(" ".join(str(fila.get("comando", "")).split())) == 0
        for _, fila, _ in registro_metricas.analizar(registro_metricas.instantanea(root / METRICAS))
    )


def _replantear_tarea(root, iid, rama, ciclo, reintentos_arnes=None):
    """Arbitraje excepcional de una ficha, nunca una nueva revisión ordinaria."""
    ficha = fichero_de(root, iid)
    informe = root / "docs/review/code_reviews" / f"{iid}-code-review.md"
    destino = informe.with_name(f"{iid}-replanteamiento.md")
    for ruta in (ficha, informe, destino):
        entrega.comprobar_ruta(root, ruta)
    ref = entrega.iniciar(root, rama) if (root / ".git").exists() else None
    huella = huella_producto(root)
    verde = _evidencia_actual_verde(root, huella, iid)
    sello = hashlib.sha256(informe.read_text(encoding="utf-8").encode()).hexdigest()
    mandato = (
        f"Eres un evaluador independiente de Artemisa y Hades. La ficha {iid} ha acumulado "
        f"{ciclo['rechazos']} rechazos. Lee `{ficha.relative_to(root).as_posix()}`, PROJECT.md si existe, "
        f"el dictamen `{informe.relative_to(root).as_posix()}` y hasta sus dos versiones anteriores en Git. "
        "Contrasta el objetivo, el impacto real, las correcciones y las pruebas; valora si queda un defecto "
        "material o si se están encadenando variantes marginales de una solución suficientemente buena. "
        f"Evidencia determinista vigente en verde: {'sí' if verde else 'no'}. "
        "No edites archivos ni Git. Devuelve exactamente una primera línea DECISION: APROBAR, CONTINUAR o BLOQUEAR "
        "y después explica brevemente qué hallazgos son relevantes, por qué y la acción concreta. "
        "APROBAR solo si cumple el objetivo y las pruebas reales de esta ficha cubren sus criterios de aceptación; "
        "no basta un comando verde irrelevante. CONTINUAR solo con una "
        "corrección concreta y proporcionada; BLOQUEAR si falta intervención humana o el diseño no converge. "
        + ("Ya se dio una oportunidad adicional: decide APROBAR o BLOQUEAR." if ciclo["continuado"] else "")
    )
    codigo, m, salida = _invocar_supervisado(
        root, "evaluador", "replantear-tarea", iid, mandato, reintentos_arnes, ref=ref
    )
    if ref:
        entrega.verificar_referencia(root, ref)
        if entrega.cambios(root):
            raise entrega.EntregaError("El evaluador no puede editar el proyecto")
    if codigo or m.get("sin_cuota"):
        mensaje = f"{iid}: evaluación independiente pendiente ({salida.strip()[-300:] or codigo})."
        print(f"[orquestar] PARAR: {mensaje}", flush=True)
        avisar(root, "bloqueo", mensaje)
        return "PENDIENTE"
    cabecera, _, razon = salida.strip().partition("\n")
    match = re.fullmatch(r"DECISION:\s*(APROBAR|CONTINUAR|BLOQUEAR)", cabecera, re.I)
    decision = match[1].upper() if match and razon.strip() else "BLOQUEAR"
    if not match or not razon.strip():
        razon = "El evaluador no emitió una decisión motivada válida."
    if decision == "APROBAR" and (not verde or not _evidencia_actual_verde(root, huella_producto(root), iid)):
        decision = "CONTINUAR"
        razon = (
            "No hay comprobaciones deterministas vigentes en verde. Verificar el trabajo real antes de aceptarlo.\n"
            + razon
        )
    if decision == "CONTINUAR" and ciclo["continuado"]:
        decision = "BLOQUEAR"
        razon = "La corrección adicional no cerró el bucle; hace falta decidir el planteamiento.\n" + razon
    if decision == "APROBAR":
        cabecera = f"**Veredicto:** APROBADO\nProducto revisado: {huella}\nDictamen Hades: {sello}"
        estado_ficha, pendiente = "completed", None
    elif decision == "CONTINUAR":
        cabecera = "**Decisión:** CONTINUAR"
        estado_ficha, pendiente = "in_progress", None
        ciclo["continuado"] = True
    else:
        cabecera = "**Decisión:** BLOQUEAR"
        estado_ficha, pendiente = "blocked", "humano"
    historico = archivar_informe(root, destino, destino.read_bytes() if destino.is_file() else None)
    if decision != "APROBAR":
        cabecera += f"\nProducto revisado: {huella}"
    cabecera += f"\nFicha: {iid}\nFecha: {ahora()}"
    if ronda := frontmatter(ficha).get("suite_ronda"):
        cabecera += f"\nReparación de suite: {ronda}"
    texto = f"{cabecera}\nEvaluador independiente: {m.get('arnes', '?')}/{m.get('modelo', '?')}\n\n{razon.strip()}\n"
    destino.write_text(texto, encoding="utf-8")
    intervencion._actualizar_estado_ficha(
        ficha,
        estado_ficha,
        pendiente,
        f"Evaluación independiente: {decision}. Ver {destino.relative_to(root).as_posix()}.",
    )
    if ref:
        entrega.confirmar(
            root,
            ref,
            f"docs(review): [{iid}] replanteamiento independiente {decision}",
            permitidas={ficha, destino, *historico},
        )
    registrar(
        root,
        {
            **m,
            "tipo": "agente",
            "fecha": ahora(),
            "rol": "evaluador",
            "paso": "replantear-tarea",
            "id": iid,
            "rama": rama,
            "codigo": codigo,
            "decision": decision,
        },
    )
    mensaje = f"{iid}: evaluación independiente {decision}. {razon.strip()[:900]}"
    print(f"[orquestar] AVISO: {mensaje}", flush=True)
    # Los dos destinos de parada deben usar el aviso ya disponible también en Telegram.
    if decision != "CONTINUAR":
        avisar(root, "bloqueo" if decision == "BLOQUEAR" else "fin", mensaje)
    return decision


def bucle(
    root: Path,
    docs: str = "docs/requirements",
    test_cmd: str | None = None,
    max_pasos: int | None = None,
    reintentos: int = 2,
    espera_max: int = 18000,
    max_rondas_version: int = 3,
    reintentos_arnes: int | None = None,
) -> int:
    root = Path(root).resolve()
    validar_lanzamiento_bucle(root, docs=docs)
    if max_pasos == 0:
        return 0
    estado_recibido = recibir_recarga(root, PID, Path(__file__))
    if estado_recibido is None:
        vivo = pid_vivo(root)
        if vivo and vivo != os.getpid():
            sys.exit(f"Ya hay un bucle en marcha (pid {vivo}).")
        excluir(root)
        escribir_pid(root, os.getpid())
    else:
        excluir(root)
    (root / PARADA).unlink(missing_ok=True)

    fallos_par: dict[tuple, int] = {}
    rondas_version: dict[str, int] = {}
    pasos_hechos = int((estado_recibido or {}).get("pasos", 0))
    suite_cmd = _comando_suite_version(root, test_cli=test_cmd)

    pila_log = contextlib.ExitStack()
    pila_log.enter_context(_salida_con_log(root))
    try:
        while True:
            if (root / PARADA).exists():
                (root / PARADA).unlink(missing_ok=True)
                print("[orquestar] PARAR: detenido a petición (--parar).", flush=True)
                return 0
            if recargar_version(Path(__file__), root, PID, {"pasos": pasos_hechos}, "orquestar"):
                return 0

            hechos, errores = ingerir(root)
            notificar_altas(root, hechos)
            for error in errores.values():
                print(f"[orquestar] Alta pendiente en el buzón: {error}", flush=True)
            est = estado(root, docs)
            terminada = est[0] == "PARAR" and est[1].startswith("Versión ") and " terminada." in est[1]
            if (root / ".git").exists() and (est[0] == "FIN" or est[:2] == ("PASO", "revisar-version") or terminada):
                if entrega.cambios(root):
                    raise entrega.EntregaError("Hay ediciones sin confirmar antes del cierre")

            if suite_cmd:
                version_cierre = None
                if est[:2] == ("PASO", "revisar-version"):
                    version_cierre = est[2]
                elif terminada:
                    version_cierre = git("branch", "--show-current", cwd=root).partition("/")[2]
                if version_cierre:
                    codigo_suite, huella_suite, salida_suite = _verificar(root, suite_cmd, capturar=True)
                    if codigo_suite:
                        motivo = _registrar_fallo_suite(
                            root, version_cierre, suite_cmd, codigo_suite, huella_suite, salida_suite
                        )
                        if motivo:
                            print(f"[orquestar] PARAR: {motivo}", flush=True)
                            avisar(root, "bloqueo", motivo)
                            return 1
                        continue

            if est[0] == "FIN":
                print(f"[orquestar] FIN: {est[1]}", flush=True)
                avisar(root, "fin", est[1])
                return 0
            if est[0] == "PARAR":
                print(f"[orquestar] PARAR: {est[1]}", flush=True)
                avisar(root, "version" if terminada else "bloqueo", est[1])
                return 0 if terminada else 1

            if max_pasos is not None and pasos_hechos >= max_pasos:
                print(f"[orquestar] PARAR: alcanzado --max-pasos={max_pasos}.", flush=True)
                return 0

            paso = est[1]
            arg = est[2] if len(est) > 2 else None
            if paso == "start-version" and not pedir_aprobacion(root, arg, "abrir"):
                return 1
            rama = est[3] if len(est) > 3 else git("branch", "--show-current", cwd=root)
            ciclo = None
            if arg and paso in ("task-dev", "bug-fix", "revisar-tarea"):
                ciclo = contexto_ejecucion.cargar_ciclo(root, rama, arg, git("rev-parse", "HEAD", cwd=root))
            else:
                contexto_ejecucion.cerrar_ciclo(root)
            opciones_ciclo = {"sesiones": ciclo["sesiones"]} if ciclo is not None else {}
            pasos_hechos += 1
            etiqueta = " ".join(str(x) for x in (paso, arg, rama) if x)
            print(f"\n[orquestar] {pasos_hechos}. PASO: {etiqueta}", flush=True)

            if paso == "revisar-documentacion":
                resultado_doc = _revisar_documentacion(root, arg, rama, reintentos_arnes)
                if resultado_doc == "OK":
                    continue
                if resultado_doc == "CUOTA" and _esperar_cuota_si_procede(root, espera_max):
                    pasos_hechos -= 1
                    continue
                print(f"[orquestar] PARAR: revisión documental pendiente para {arg}.", flush=True)
                return 1

            # Pasos de revisión: Hades directo sin agente secretario
            if paso in perfiles.REVISION:
                res_rev, m_rev = _ejecutar_revision_directa(root, paso, arg, rama, reintentos_arnes, **opciones_ciclo)
                if ciclo is not None:
                    contexto_ejecucion.guardar_ciclo(root, ciclo, git("rev-parse", "HEAD", cwd=root))
                if res_rev == "CUOTA":
                    pasos_hechos = max(0, pasos_hechos - 1)
                    if _esperar_cuota_si_procede(root, espera_max) or (root / PARADA).exists():
                        continue
                    print(f"[orquestar] PARAR: Hades sin cuota en {etiqueta}.", flush=True)
                    return 1
                if res_rev == "OK":
                    if ciclo is not None:
                        contexto_ejecucion.cerrar_ciclo(root)
                    fallos_par.pop((paso, arg), None)
                    if paso == "revisar-version" and arg:
                        rondas_version.pop(arg, None)
                    continue
                if m_rev.get("codigo"):
                    if m_rev.get("diagnostico") == "parada_solicitada":
                        continue
                    return 1
                if res_rev == "RECHAZADO" and paso == "revisar-tarea" and arg:
                    ficha = fichero_de(root, arg)
                    rev_path = root / f"docs/review/code_reviews/{arg}-code-review.md"
                    rev_txt = rev_path.read_text(encoding="utf-8", errors="replace") if rev_path.is_file() else ""
                    motivo_humano = supervision.motivo_humano(0, rev_txt)
                    if motivo_humano:
                        avisar(root, "bloqueo", f"{arg} bloqueada por Hades. {motivo_humano}")
                    else:
                        ciclo["rechazos"] += 1
                        n = ciclo["rechazos"]
                        contexto_ejecucion.guardar_ciclo(root, ciclo, git("rev-parse", "HEAD", cwd=root))
                        if n > reintentos:
                            decision = _replantear_tarea(root, arg, rama, ciclo, reintentos_arnes)
                            if decision in ("APROBAR", "BLOQUEAR"):
                                contexto_ejecucion.cerrar_ciclo(root)
                                if decision == "APROBAR":
                                    continue
                                return 1
                            if decision == "PENDIENTE":
                                return 1
                            contexto_ejecucion.guardar_ciclo(root, ciclo, git("rev-parse", "HEAD", cwd=root))
                            continue
                    _reabrir_por_rechazo(root, ficha, rev_path, motivo_humano)
                    if (root / ".git").exists() and ficha:
                        subprocess.run(
                            ["git", "add", str(ficha.relative_to(root))], cwd=root, env=_git_env(), check=False
                        )
                        subprocess.run(
                            ["git", "commit", "-qm", f"docs(plan): reabrir {arg} tras revision"],
                            cwd=root,
                            env=_git_env(),
                            check=False,
                        )
                    if motivo_humano:
                        contexto_ejecucion.cerrar_ciclo(root)
                        registrar(
                            root,
                            {
                                "tipo": "supervision",
                                "fecha": ahora(),
                                "rol": "hades",
                                "paso": paso,
                                "id": arg,
                                "diagnostico": "intervencion",
                                "decision": "parar",
                            },
                        )
                        return 1
                    contexto_ejecucion.guardar_ciclo(root, ciclo, git("rev-parse", "HEAD", cwd=root))
                    continue
                if res_rev == "RECHAZADO" and paso == "revisar-version" and arg:
                    msg = _confirmar_rechazo_version(root, arg, rama)
                    if msg:
                        print(f"[orquestar] PARAR: {msg}", flush=True)
                        avisar(root, "bloqueo", msg)
                        return 1
                    rondas = rondas_version.get(arg, 0) + 1
                    rondas_version[arg] = rondas
                    if rondas > max_rondas_version:
                        msg = (
                            f"Límite de {max_rondas_version} rondas de revisión/resolución alcanzado para {arg}; "
                            f"revisa docs/review/versions/{arg}-arquitectura.md."
                        )
                        print(f"[orquestar] PARAR: {msg}", flush=True)
                        avisar(root, "bloqueo", msg)
                        return 1
                    print(
                        f"[orquestar] revisar-version {arg} rechazada (ronda {rondas}/{max_rondas_version}); "
                        f"pasando a resolución autónoma.",
                        flush=True,
                    )
                    continue

            else:
                # Un reinicio tras un fallo de Git puede llegar aquí con deuda del informe pendiente.
                if paso == "resolver-version" and arg:
                    msg = _confirmar_rechazo_version(root, arg, rama, escalar=False)
                    if msg:
                        print(f"[orquestar] PARAR: {msg}", flush=True)
                        avisar(root, "bloqueo", msg)
                        return 1
                huella_antes = (
                    huella_producto(root),
                    tuple((i["id"], i["status"]) for i in backlog(root)),
                    git("branch", "--show-current", cwd=root),
                )
                prompt = construir_prompt_paso(root, paso, arg)
                rol_paso = "artemisa" if paso in perfiles.DESARROLLO else "atenea"
                dif = perfiles.dificultad_de(root, arg, fichero_de)
                codigo, m, salida = _ejecutar_paso(
                    root, rol_paso, paso, arg, rama, prompt, docs, reintentos_arnes, **opciones_ciclo
                )
                if ciclo is not None:
                    contexto_ejecucion.guardar_ciclo(root, ciclo, git("rev-parse", "HEAD", cwd=root))
                if salida:
                    print(salida, flush=True)
                if m.get("sin_cuota"):
                    pasos_hechos = max(0, pasos_hechos - 1)
                    if _esperar_cuota_si_procede(root, espera_max) or (root / PARADA).exists():
                        continue
                    print(f"[orquestar] PARAR: {rol_paso} sin cuota en {etiqueta}.", flush=True)
                    return 1

                huella_despues = (
                    huella_producto(root),
                    tuple((i["id"], i["status"]) for i in backlog(root)),
                    git("branch", "--show-current", cwd=root),
                )
                progreso = huella_despues != huella_antes and codigo == 0
                registrar(
                    root,
                    {
                        **m,
                        "tipo": "paso",
                        "fecha": ahora(),
                        "paso": paso,
                        "id": arg or "",
                        "rama": rama,
                        "rol": rol_paso,
                        "dificultad": dif,
                        "codigo": codigo,
                        "progreso": progreso,
                    },
                )
                if codigo or m.get("intervencion"):
                    if m.get("diagnostico") == "parada_solicitada":
                        continue
                    if not codigo:
                        avisar(root, "bloqueo", m["intervencion"])
                    return 1
                if progreso:
                    fallos_par.pop((paso, arg), None)
                    continue

            # Gestión uniforme de falta de progreso con tope corto
            n_sin = fallos_par.get((paso, arg), 0) + 1
            fallos_par[(paso, arg)] = n_sin
            print(f"[orquestar] {etiqueta}: sin progreso ({n_sin}/{reintentos})", flush=True)
            if n_sin >= reintentos:
                if arg and paso in perfiles.DESARROLLO and fichero_de(root, arg):
                    ficha = fichero_de(root, arg)
                    intervencion._actualizar_estado_ficha(
                        ficha, "blocked", "humano", f"Bloqueado tras {n_sin} intentos sin progreso."
                    )
                    if (root / ".git").exists() and ficha:
                        subprocess.run(
                            ["git", "add", str(ficha.relative_to(root))], cwd=root, env=_git_env(), check=False
                        )
                        subprocess.run(
                            ["git", "commit", "-qm", f"docs(plan): bloquear {arg} por falta de progreso"],
                            cwd=root,
                            env=_git_env(),
                            check=False,
                        )
                    avisar(root, "bloqueo", f"{arg} bloqueada tras {n_sin} intentos sin progreso.")
                    continue
                msg = f"{etiqueta} detenido tras {n_sin} intentos sin progreso."
                print(f"[orquestar] PARAR: {msg}", flush=True)
                avisar(root, "error", msg)
                return 1
    except intervencion.RegistroError as exc:
        print(f"[orquestar] PARAR: {exc}", flush=True)
        avisar(root, "bloqueo", str(exc))
        return 1
    except (entrega.EntregaError, altas_backlog.AltaError) as exc:
        msg = f"Entrega detenida. {exc}. Revisa git status antes de reanudar."
        print(f"[orquestar] PARAR: {msg}", flush=True)
        avisar(root, "bloqueo", msg)
        return 1
    except Exception as exc:
        msg = f"Fallo inesperado del bucle: {type(exc).__name__}: {exc}"
        try:
            print(f"[orquestar] ERROR: {msg}", flush=True)
        except Exception:
            pass
        avisar(root, "error", msg)
        raise
    finally:
        try:
            limpiar_pid_si_coincide(root, os.getpid())
        finally:
            pila_log.close()


# ------------------------------------------------------------------ CLI


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except intervencion.RegistroError as error:
        print(f"[orquestar] {error}", file=sys.stderr)
        return 1


def _main(argv):
    ap = argparse.ArgumentParser(description="Orquestador ligero de Adevv.")
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="raíz del proyecto")
    ap.add_argument("--docs", default="docs/requirements", help="directorio de documentos de requisitos")
    ap.add_argument("--estado", action="store_true", help="muestra el estado actual y sale")
    ap.add_argument("--parar", action="store_true", help="pide parar al terminar el paso en curso")
    ap.add_argument("--fondo", action="store_true", help="ejecuta el bucle en segundo plano")
    ap.add_argument(
        "--agentes", "--agents", action="store_true", help="muestra agentes configurados y estado de cuotas"
    )
    ap.add_argument(
        "--metricas", "--metrics", nargs="?", const="ultima", help="consulta métricas (ultima, todas, vX.Y)"
    )
    ap.add_argument("--version-filtro", help=argparse.SUPPRESS)
    ap.add_argument("--csv", nargs="?", const="-", help="exporta métricas en CSV")
    ap.add_argument("--verificar", metavar="CMD", help="ejecuta comando con caché por huella de producto")
    ap.add_argument(
        "--agente", choices=("atenea", "artemisa", "hades", "clio", "cronos"), help="invoca directamente a un rol"
    )
    ap.add_argument("--revision", help=argparse.SUPPRESS)
    ap.add_argument("--perfil-ficha", metavar="ID", help="muestra los perfiles efectivos de la ficha sin ejecutarla")
    ap.add_argument("--prompt", help="texto del prompt para --agente")
    ap.add_argument("--prompt-file", type=Path, help="fichero con el prompt para --agente")
    ap.add_argument("--preguntas", action="store_true", help="lista preguntas humanas pendientes")
    ap.add_argument("--avisar", nargs=3, metavar=("ID", "CAMBIO", "MOTIVO"), help="informa sin bloquear el trabajo")
    ap.add_argument("--aprobacion", nargs=2, metavar=("ID", "ACCION"), help="solicita o consulta una excepción")
    ap.add_argument(
        "--decision", choices=("sí", "si", "no"), help="decisión explícita ya recibida en el chat de origen"
    )
    ap.add_argument("--renovar", action="store_true", help="abre una nueva solicitud tras una denegación")
    ap.add_argument("--preguntar", nargs=2, metavar=("ID", "PREGUNTA"), help="registra bloqueo con pregunta humana")
    ap.add_argument("--responder", nargs=2, metavar=("Q_ID", "RESPUESTA"), help="responde una pregunta humana")
    ap.add_argument("--test", help="comando de suite completa al cerrar versión")
    ap.add_argument("--max-pasos", type=int, help="máximo de pasos a ejecutar")
    ap.add_argument("--reintentos", type=int, default=2, help="intentos máximos sin progreso por ítem")
    ap.add_argument(
        "--reintentos-arnes", type=int, default=None, help="máximo de reintentos inmediatos por fallo técnico del arnés"
    )
    ap.add_argument("--espera-max", type=int, default=18000, help="segundos máximos de espera de cuota")

    raw_args = list(sys.argv[1:] if argv is None else argv)
    a = ap.parse_args(raw_args)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    root = a.root.resolve()
    if (a.decision or a.renovar) and not a.aprobacion:
        ap.error("--decision y --renovar requieren --aprobacion")

    if a.estado:
        huerfano = pid_huerfano(root)
        if huerfano:
            print(f"[orquestar] AVISO: bucle caído (pid {huerfano} terminó inesperadamente).")
        est = _estado_visible(root, a.docs)
        print(f"[orquestar] {est[0]}: " + " ".join(str(x) for x in est[1:] if x))
        if est[:2] == ("PASO", "revisar-tarea"):
            print(diagnostico_revision(root, est[2], fichero_de(root, est[2])))
        return 0
    if a.parar:
        if pid_vivo(root):
            excluir(root)
            (root / PARADA).touch()
            print("[orquestar] parará al terminar el paso en curso.")
        else:
            (root / PID).unlink(missing_ok=True)
            (root / PARADA).unlink(missing_ok=True)
            print("[orquestar] no hay ningún bucle en marcha.")
        return 0
    if a.perfil_ficha:
        ficha = fichero_de(root, a.perfil_ficha)
        if not ficha:
            print(f"Ficha no encontrada: {a.perfil_ficha}", file=sys.stderr)
            return 2
        dif = perfiles.dificultad_de(root, a.perfil_ficha, fichero_de)
        paso = "bug-fix" if a.perfil_ficha.startswith("B-") else "task-dev"
        resueltos = {}
        for rol, paso_rol in (("artemisa", paso), ("hades", "revisar-tarea")):
            _, cfg = perfiles.rol_de(root, paso_rol, dif, a.perfil_ficha, fichero_de, rol_explicito=rol)
            resueltos[rol] = perfiles.perfil_visible(cfg)
        print(json.dumps(resueltos, indent=2, ensure_ascii=False))
        return 0
    if a.agentes:
        print(informe_agentes(root))
        return 0
    if a.metricas is not None:
        alcance = a.version_filtro or a.metricas
        return metricas.mostrar(root, backlog(root), alcance, a.csv, sys.stdout)
    if a.verificar:
        return verificar(root, a.verificar)
    if a.preguntas:
        print(intervencion.consulta(root))
        return 0
    if a.avisar:
        iid, cambio, motivo = (s.strip() for s in a.avisar)
        if not (iid and cambio and motivo):
            ap.error("--avisar requiere ID, cambio y motivo")
        _comunicar(root, "aviso", f"Aviso informativo · {iid} · {cambio}. Motivo: {motivo}")
        return 0
    if a.aprobacion:
        iid, accion = (s.strip() for s in a.aprobacion)
        if not iid or not accion:
            ap.error("--aprobacion requiere ID y acción")
        excluir(root)
        decision = "sí" if a.decision == "si" else a.decision
        return 0 if pedir_aprobacion(root, iid, accion, decision, renovar=a.renovar) else 1
    if a.preguntar:
        iid, pregunta = a.preguntar

        def confirmar_bloqueo(ficha, qid):
            ruta = ficha.relative_to(root).as_posix()
            entrega._git(root, "add", "--", ruta)
            entrega._git(root, "commit", "--only", "-qm", f"docs(plan): bloquear {iid} por pregunta {qid}", "--", ruta)

        try:
            qid = intervencion.solicitar(
                root,
                _proxy_motor(),
                iid,
                pregunta,
                git("branch", "--show-current", cwd=root),
                al_bloquear=None if os.environ.get("ORQUESTAR_PASO") else confirmar_bloqueo,
            )
        except (ValueError, OSError, entrega.EntregaError) as error:
            print(f"[orquestar] PARAR: {error}", file=sys.stderr)
            return 1
        print(f"[orquestar] pregunta registrada ({qid}) para {iid}.")
        return 0
    if a.responder:
        ok, msg = _responder(root, "cli", *a.responder)
        print(msg)
        return 0 if ok else 1
    if a.agente:
        texto = a.prompt or (a.prompt_file.read_text(encoding="utf-8") if a.prompt_file else sys.stdin.read())
        return agente(root, a.agente, texto, a.reintentos_arnes)
    if a.fondo:
        return en_fondo(root, raw_args)

    return bucle(
        root,
        docs=a.docs,
        test_cmd=a.test,
        max_pasos=a.max_pasos,
        reintentos=a.reintentos,
        espera_max=a.espera_max,
        reintentos_arnes=a.reintentos_arnes,
    )


if __name__ == "__main__":
    sys.exit(main())
