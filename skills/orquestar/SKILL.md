---
name: orquestar
description: Lleva un producto de la idea a su última tarea sin parar. Invocada por una persona, lanza el bucle desatendido, informa de cómo va o lo para; el bucle deduce la fase del disco y continúa desde donde toque. Invocada por el bucle, ejecuta el paso indicado en modo orquestado.
---

# Skill: Orquestar (/orquestar)

## Uso humano y desde agente IA
- **Lanzar desde un agente IA (Antigravity, Claude Code, Codex):** ejecuta `adevv orquestar` **sin `--fondo`** activando el modo demonio/background nativo de tu herramienta de comandos (`IsDaemon: true` en Antigravity, `run_in_background: true` en Claude Code). **Nunca uses `--fondo` desde un agente IA**: `--fondo` termina el proceso padre al instante y el arnés mata el árbol de subprocesos al cerrar el comando. Tras lanzarlo, comprueba con `adevv orquestar --estado` que sigue en marcha sin aviso de caída.
- **Lanzar desde una terminal humana:** `adevv orquestar --fondo`
- **Ver estado:** `adevv orquestar --estado`. Dale tiempo al comando y usa el seguimiento de procesos del arnés para esperar su salida. En Windows, los volcados temporizados con `faulthandler.dump_traceback_later()` pueden cerrar Python mientras inspeccionan sus hilos.
- **Parar al acabar el paso actual:** `adevv orquestar --parar`
- **Consultar métricas y costes:** `adevv orquestar --metricas [ultima|todas|vX.Y]`
- **Preguntas humanas pendientes:** `adevv orquestar --preguntas` y `adevv orquestar --responder <Q-ID> "<respuesta>"`

## Decisiones y avisos
- Anota en la ficha el cambio, motivo y responsable. Decide los detalles técnicos y administrativos sin pedir permiso. Cuando una decisión sea delicada, dudosa, modifique requisitos o añada algo no pedido dentro del objetivo, explícala en el chat de origen y usa `adevv orquestar --avisar <ID> "<cambio>" "<motivo>"`. Continúa sin esperar respuesta. Propón aparte las mejoras ajenas al objetivo.
- Solo las excepciones requieren aprobación. Usa `adevv orquestar --aprobacion <versión> abrir`, `adevv orquestar --aprobacion <versión> "cerrar y publicar"` o `adevv orquestar --aprobacion <ID> "reasignar de <origen> a <destino>"` según el alcance concreto. Si el usuario ya decidió explícitamente en el chat de origen, añade `--decision sí` o `--decision no`. Nunca decidas en su nombre.
- El motor solicita la apertura antes de invocar `start-version`. Al lanzar o consultar el bucle, comprueba `--estado` y `--preguntas`. Comunica la solicitud con su Q-ID en el chat de origen si está disponible. El motor la envía también a Telegram si está configurado. Registra la respuesta del chat con `--responder <Q-ID> sí` o `no`. También sirve `/responder <Q-ID> sí` o `no` en Telegram. Basta una respuesta.
- Repite la misma consulta `--aprobacion`. Solo el código 0 permite esa operación. Ante silencio o denegación déjala en espera y conserva el resto del trabajo. Usa `--renovar` tras una denegación solo si el usuario reabre la cuestión. Si el bucle se detuvo al pedir apertura, relánzalo al recibir aprobación.
- Los agentes se turnan en la única carpeta principal y rama activa. Deja en espera cualquier petición de trabajo paralelo.

## Supervisión y recuperación
Una ficha `completed` tiene la implementación terminada. Tras una entrega individual, consulta `adevv orquestar --estado` y confirma las ediciones locales antes de reanudar el bucle para que Hades haga la revisión pendiente. Consulta `adevv fichas-pendientes <versión>` para ver qué impide el cierre.

Conserva los dictámenes y su historial. La limpieza es manual. Solo ante una petición o incidencia concreta, localiza la ficha y sus informes por ID, compara la referencia revisada y recupera lo que falte sin sobrescribir trabajo local.

El bucle y `--agente` revisan el progreso cada 15 minutos. El supervisor compara el contenido del producto y del informe de revisión con los estados anteriores y reconoce operaciones nuevas del arnés. Los latidos, los identificadores y las repeticiones por sí solos no acreditan avance. Cada diagnóstico y su decisión quedan registrados en `orquestar_metricas.jsonl`.

No hay un límite total por defecto. Puedes fijar `timeout_s` para imponerlo. El umbral de silencio `inactividad_s` es de 900 segundos. Los cambios en disco también cuentan como progreso durante el silencio.

Ante un fallo técnico, el motor usa las reservas permitidas o reintenta inmediatamente dentro del paso, conservando el mandato, el perfil, las ediciones y la sesión disponible. Un perfil estricto nunca cambia de candidato. El motor se detiene y avisa si necesita una decisión humana o si reaparece el mismo fallo sin avance. `--reintentos-arnes` o `reintentos_arnes` limitan los reintentos a tres por defecto. El valor cero los desactiva. `esperas_reintento_s` ya no introduce pausas. Las cuotas del proveedor conservan su propio plazo de recuperación.

## Modo orquestado (cuando te invoca el bucle)
1. **Un solo paso:** trabaja únicamente en el proyecto. Verifica los cambios y déjalos sin preparar. El motor gestiona la rama, el índice y el commit local. Esta regla prevalece sobre las indicaciones de Git de las skills interactivas. No pidas más permisos ni desactives el aislamiento.
2. **Autonomía sin ceremonias:** sigue la política activa (`PROJECT.md` o política base). Si un bloqueo externo real impide avanzar sin decisión humana, regístralo con `adevv orquestar --preguntar <ID> "<pregunta concreta>"` y termina.
3. **Verificación focalizada con caché:** usa `adevv orquestar --verificar "<comando>"` (cacheado por huella de producto: editar documentos de plan o revisión no invalida las pruebas).

| Paso | Qué hacer | Hecho cuando |
|---|---|---|
| `ciclo-requisitos` | Ejecuta `/ciclo-requisitos` sobre `<docs>/requirements.md` sin preguntas interactivas | existe `<docs>/req_analysis.md` |
| `platform-plan` | Ejecuta `/platform-plan` | existe `<docs>/platform_plan.md` |
| `work-plan` | Ejecuta `/work-plan` dejando tareas con `version` y `depende_de` | existe `<docs>/work_plan.md` |
| `start-version` | Actualiza los manifiestos con la versión indicada | manifiestos alineados en el árbol de trabajo |
| `task-dev` | Ejecuta `/task-dev <ID>` | ficha en `status: completed` y cambios verificados |
| `bug-fix` | Ejecuta `/bug-fix <ID>` | ficha en `status: completed` y cambios verificados |
| `revisar-documentacion` | Revisa la documentación de uso afectada y registra correcciones en la misma versión | dictamen vigente sin correcciones |
| `resolver-version` | Resuelve los hallazgos bloqueantes de `docs/review/versions/<V>-arquitectura.md` (o escala con `--preguntar <V>`) | correcciones verificadas |
| `revisar-producto` | Ejecuta `/revisar-producto` sobre la versión | `vX.Y-producto.md` con `**Decisión:** PENDIENTE` |
| `aplicar-producto` | Ejecuta `/revisar-producto` (`aplicar-producto`) | `**Decisión:** APLICADA` |

*(El motor lanza las revisiones `revisar-plataforma`, `revisar-tarea`, `revisar-documentacion` y `revisar-version` directamente con Hades).*
