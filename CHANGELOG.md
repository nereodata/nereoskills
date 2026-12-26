# Changelog

Todos los cambios relevantes de este proyecto se documentan en este archivo.

## [1.5.3] - 2026-12-26

### Corregido

- **B-ADV-0071**. La instalación y la actualización incorporan instrucciones globales para Codex, Claude Code y Antigravity. En proyectos con `task_config.yaml`, el agente debe usar la skill correspondiente y comprobar la rama y la ficha antes de desarrollar. Se conservan las preferencias personales.
- Los commits locales validados se hacen sin pedir confirmación. El envío al remoto requiere autorización expresa.
- **T-ADV-0073**. El README explica [cómo comprobar la vuelta a 1.5.2](README.md#cómo-comprobar-la-vuelta-a-152) cuando un conflicto deja activas instrucciones de la 1.5.3.
- Si vienes de una versión anterior, actualiza también la CLI con pip o uv y repite `adevv instalar` cuando no haya bucles activos. Consulta la guía de instalación del README.

## [1.5.2] - 2026-12-26

### Corregido

- **B-ADV-0069**. Al registrar preguntas y respuestas, Adevv conserva el propietario y los permisos de la ficha. En Windows, la cuenta original mantiene el acceso aunque el agente trabaje desde otra cuenta.

## [1.5.1] - 2026-12-26

### Añadido

- **T-ADV-0067**. Las fichas conservan el motivo y responsable de los cambios. Los avisos informativos permiten continuar y las excepciones requieren una única decisión desde el chat de origen o Telegram.

### Corregido

- **B-ADV-0068**. Autonomía adaptada a funcionalidades nuevas o existentes; intervención mínima suficiente y revisión del exceso de alcance.
- **Compatibilidad y cierre**. Se conservan las preguntas históricas incorporadas, se detectan las rutas críticas con punto inicial y se exige un dictamen transversal válido.

- **v1.5.1 · H-07 a H-09**. Artemisa impide reutilizar una aprobación para otra entrega individual. La publicación directa y Telegram comprueban el mismo dictamen de arquitectura. El resumen enlaza al informe sin anticipar el resultado.
- **v1.5.1 · H-05 y H-06**. Las preguntas respetan el cierre de las fichas. Las respuestas reactivan también fichas UTF-8 con BOM y se pueden reintentar si falla la escritura.
- **T-ADV-0070**. El diagrama de orquestación muestra la prioridad de las revisiones pendientes al reanudar el bucle y los bloqueos que impiden cerrar la versión.
- **T-ADV-0069**. El README aclara cuándo se confirma una entrega y cómo reanudar la revisión pendiente tras una ejecución individual.
- **T-ADV-0068**. Las entregas individuales quedan pendientes de revisión independiente. El motor conserva cada dictamen y explica cómo resolver informes ausentes o asignados a otra ficha.
- **T-ADV-0066**. El bucle y las órdenes individuales comprueban la carpeta principal, la rama y la versión de la ficha. El cierre detecta inventarios incompletos y pendientes de versiones anteriores.

## [1.5.0] - 2026-12-26

### Corregido

- **B-ADV-0066**. Evaluación independiente ante rechazos repetidos, con aceptación motivada, corrección acotada o aviso de intervención humana.
- **B-ADV-0067**. Continuidad de los hilos independientes de Artemisa y Hades durante la ficha, incluida la reanudación del bucle.

## [1.4.0] - 2026-12-18

### Añadido

- **T-ADV-0046**. Antes del cierre, Hades revisa también las guías afectadas que quedaron fuera del cambio. El motor registra las correcciones en la misma versión y exige un informe vigente para publicar.
- **T-ADV-0047**. Adevv comprueba el cierre de la versión anterior al abrir otra. La publicación integra y valida los cambios desde la carpeta principal y conserva las ediciones si falla la comprobación.

### Corregido

- **B-ADV-0061**. En Windows, el revisor aislado puede leer el parche documental y entregar su informe en una carpeta temporal con los permisos heredados del proyecto.

### Pruebas

- **B-ADV-0038**. Dos regresiones en Linux comprueban que el lanzador termina también a los descendientes al agotarse el plazo o la espera posterior al resultado JSON.
- **T-ADV-0043**. Las pruebas reutilizan historiales Git aislados y evitan consultas al equipo y a remotos externos. Se mantienen integraciones reales para comprobar la publicación y la recuperación ante fallos.

## [1.3.13] - 2026-12-17

### Corregido

- **B-ADV-0060**. El orquestador y Telegram distinguen el avance real de la salida repetida. El motor conserva las sesiones que siguen progresando y recupera los fallos técnicos dentro de la entrega en curso, con el perfil y las reservas configurados.

## [1.3.12] - 2026-12-16

### Corregido

- **B-ADV-0059**. En Windows, Codex podía iniciar o reanudar una sesión en modo de solo lectura y bloquear el trabajo de Artemisa. Adevv selecciona explícitamente el sandbox de Windows para mantener `workspace-write` sin cargar la configuración personal. Los comandos del agente siguen sin acceso a la red.

## [1.3.11] - 2026-12-16

### Seguridad

- **T-ADV-0045**. Los agentes de desarrollo y revisión usan permisos restringidos. El motor valida las ediciones y crea el commit local de cada paso. Consulta la [guía de permisos y recuperación](docs/orquestacion.md#permisos-y-commits-del-bucle).
- Codex usa `workspace-write`, Antigravity activa su sandbox y Claude Code trabaja con herramientas de archivos sin terminal. Gemini CLI y Cursor quedan deshabilitados hasta contar con una política de aislamiento compatible.

## [1.3.10] - 2026-12-16

### Corregido

- **T-ADV-0044**: los perfiles estrictos por rol conservan el modelo y el esfuerzo elegidos sin conmutar a reservas. `adevv orquestar --perfil-ficha ID` muestra los perfiles antes de ejecutar la tarea.
- **B-ADV-0058**: `adevv orquestar --estado` reutiliza las rutas de las fichas que ya ha leído y evita recorrer de nuevo el backlog por cada revisión pendiente.

## [1.3.9] - 2026-12-08

### Corregido

- Las altas de tareas y bugs confirman el ID, la rama y el hash después de verificar el commit de la ficha y sus adjuntos. La numeración se coordina entre worktrees y el buzón de Telegram conserva las solicitudes si falla Git.

### Añadido

- La apertura y el cierre de una versión avisan si quedan fichas de esa versión pendientes de integrar desde otros worktrees.

## [1.3.8] - 2026-12-02

### Corregido

- **B-ADV-0057** — Cuando la suite de cierre falla, el orquestador registra el fallo en la versión activa, ejecuta `bug-fix` y vuelve a comprobar la suite. Si el fallo persiste, reabre el mismo bug, conserva los intentos entre lanzamientos y escala la dificultad hasta agotar el límite.

## [1.3.7] - 2026-11-22

### Corregido

- **B-ADV-0056 (`skills/orquestar/perfiles.py`, `skills/orquestar/orquestar.py`)** — Recuperados los reintentos periódicos con espera creciente y el sondeo de cuotas sin hora: cualquier fallo técnico del arnés (`codigo != 0`) en `_invocar_con_reservas` prueba también los candidatos de `reserva` (respetando tareas ya cerradas en disco y `estricto: true`); si fallan todos los candidatos por causa técnica (red, `5xx`, timeout `124`), `bucle()` ejecuta reintentos periódicos con espera creciente (`60 s`, `300 s`, `900 s` por defecto; `--reintentos-arnes` / `reintentos_arnes` y `esperas_reintento_s` en `orchestration.json`) publicando `orquestar.espera`, respetando `--parar` y sin consumir `--max-pasos` ni bloquear la ficha como `sin progreso`; y `fallo_cuota` sondea cada `300 s` (`cuota_reintento_s`) ante errores de cuota sin hora explícita, soportando además duraciones compuestas `XhYmZs`.

## [1.3.6] - 2026-11-21

### Corregido

- **B-ADV-0054 (`skills/orquestar/perfiles.py`, `skills/orquestar/orquestar.py`, `skills/telegram_gateway/gateway.py`)** — Eliminados los bloqueos indefinidos del orquestador ante subprocesos de arnés colgados: activada la salida en streaming con señales de vida en tiempo real en `claude` (`-p --verbose --output-format stream-json`), `agy` (`--output-format stream-json`) y `codex` (`--json`); aislamiento del árbol de procesos en `lanzar()` mediante `Job Object` de Windows (`KILL_ON_JOB_CLOSE`) y sesión POSIX propia, con lectura no bloqueante, gracia de cierre tras recibir el evento JSON final (`10 s`), watchdog de inactividad (`inactividad_s`, `900 s` por defecto) y tope total por paso (`timeout_s`, `2700 s` por defecto); y conmutación automática al siguiente candidato de `reserva` ante `codigo == 124` tanto en `_invocar_con_reservas` como en `gateway.invocar` (respetando tareas ya cerradas en disco y perfiles con `estricto: true`).

## [1.3.5] - 2026-11-18

### Corregido

- **B-ADV-0053 (`skills/orquestar`, `skills/telegram_gateway`, `README.md`)** — Evitada la muerte silenciosa del bucle al lanzarlo desde agentes IA: `skills/orquestar/SKILL.md` instruye a los agentes IA a ejecutar `adevv orquestar` sin `--fondo` mediante el modo demonio/background nativo de su herramienta (reservando `--fondo` para terminales humanas), `bucle()` en primer plano vuelca también su salida a `orquestar.log` sin duplicarla cuando `stdout` ya apunta al fichero, `--estado` y `parte()` informan explícitamente de `orquestar.pid` huérfano (`caído`), y `gateway.py` detecta en su bucle de polling cualquier caída abrupta del bucle enviando aviso inmediato por Telegram y limpiando el PID huérfano.

## [1.3.4] - 2026-11-16

### Corregido

- **orquestar (`orquestar.py`, `revisiones.py`, `intervencion.py`)** — Eliminada la parada automática tras un `RECHAZADO` de Hades en `revisar-version`: los hallazgos con `destino: registrar` se registran automáticamente como deuda en `docs/plan/bugs/` (`status: backlog`, sin versión), los de `destino: descartar` se ignoran y los bloqueantes pasan al paso autónomo `resolver-version` con límite de rondas (`max_rondas_version`, por defecto `3`), escalando mediante `--preguntar` solo si Hades o el agente solicitan una decisión humana.

## [1.3.3] - 2026-11-16

### Corregido

- **orquestar (`intervencion.py`)** — Añadida retrocompatibilidad para leer `tarea_id` como fallback de `item_id` en preguntas humanas pendientes (`solicitar`, `consulta`, `responder`), evitando `KeyError('item_id')` con ficheros `orquestar_preguntas.json` previos a `1.3.x`.
- **orquestar (`orquestar.py`)** — Flexibilizada la validación de versión en `_version_activa_distinta` y `recargar_version` para aceptar versiones con sufijo `.dev`/PEP 440 o prefijo `v` manteniendo la guarda contra *path traversal*.
- **telegram_gateway (`lector_proyecto.py`)** — Añadidos `.orchestration`, `dist`, `build`, `.next`, `.nuxt`, `target`, `.cache`, `coverage`, `.tox`, `.nox`, `.parcel-cache` y `.turbo` a `DIRECTORIOS_OMITIDOS`, y aplicado corte temprano en `_es_binario` al alcanzar el límite del índice en repositorios grandes.

## [1.3.2] - 2026-11-15

### Corregido

- **orquestar / Hades** — Eliminado el bloqueo automático por contador de rechazos en `revisar-tarea`: al superar `reintentos`, la ficha escala su `dificultad` (`sencilla` → `media` → `dificil`) y reintenta resolviendo los hallazgos; solo pasa a `blocked` (`pendiente_de: humano`) cuando Hades o el agente solicitan explícitamente intervención humana (`para: humano` o `--preguntar`).

## [1.3.1] - 2026-11-15

### Corregido

- **orquestar** — Priorizado el estado `in_progress` sobre `bug-fix` en la ordenación de ítems elegibles de `skills/orquestar/orquestar.py`, de modo que una tarea ya iniciada se termine antes de atender bugs pendientes en estado `planned`.

## [1.3.0] - 2026-11-14

### Cambiado

- **T-ADV-0042** — Reescrito desde cero el motor de orquestación (`skills/orquestar/orquestar.py`, `perfiles.py`, `intervencion.py`, `adevv/revisiones.py`, `adevv/contexto_ejecucion.py`) eliminando 42 archivos redundantes (~24.000 líneas retiradas frente a ~3.200 añadidas, incluidas 29 suites de test que se empaquetaban dentro de `skills/`): invocación directa a Hades desde Python sin «agentes secretarios» en `revisar-plataforma`, `revisar-tarea` y `revisar-version`, caché de verificación por `huella_producto` inmune a commits en `docs/plan/` y `docs/review/`, evaluación perezosa de detección de procesos en CLI/sincronizador (`adevv/cli.py`, `adevv/sync.py`), preservación íntegra de métricas (`orquestar_metricas.jsonl`), control de modelos/dificultad/perfiles/cuotas/reservas y reducción de la suite completa de `501s` a `~45s` (>11x más rápida; `test_orquestar.py` en `< 1s`).

## [1.2.0] - 2026-11-14

### Añadido

- **T-ADV-0038** — Comando `/desbloquear <Q-ID> <respuesta>` (`/unblock`) en el gateway de Telegram apoyado en la operación durable de `/responder`: comparte autorización, validación, persistencia e idempotencia, recupera la tarea en el planificador respetando dependencias y parada manual, y explica el motivo conservando el estado ante esperas de cuota o intervenciones técnicas sin pregunta humana.
- **T-ADV-0041** — Flujo autónomo ligero activo por defecto (`PROJECT.md` o política base embebida) sin subfases ceremoniales ni revisiones a mitad de tarea: memoria de relevo portable (`--checkpoint`), presupuestos duros separados de cuota, enrutado y esperas locales por ítem (`DECISION_ITEM`), verificación determinista (`unittest` + `ruff`) y revisión independiente post-verde proporcional a superficies críticas.
- **T-ADV-0039** — Cada llamada entrega su resultado con su objetivo, entradas, perfil y llamada padre. La ratificación de una revisión resuelve su espera anterior y permite continuar tras un rechazo de otro alcance. La cuota del proveedor conserva su recuperación.

### Corregido

- **B-ADV-0031** — Unificado el circuito de evidencias e identidad compuesta del árbol entre `orquestar.py`, `chequeos.py` y `release_tools.py` para reutilizar verificaciones vigentes en árbol principal y worktrees aislados.
- **B-ADV-0049** — La conversación libre de Telegram consulta en modo estricto de solo lectura los ficheros del proyecto en `claude`, `codex` y `agy` (citando rutas reales y releyendo cambios en disco en turnos posteriores), deniega escrituras, borrados, ejecución de comandos, control de procesos y lectura de `.env*`/`.git`, limpia `CODEX_WINDOWS_REGISTERED_CORE` en Windows y conmuta a reservas ante suscripción deshabilitada o respuesta vacía sin inventar datos.
- **B-ADV-0050** — Protegidas las consultas Git en entornos aislados sin `git` en `PATH` y corregido el redondeo entero por exceso (`math.ceil`) en esperas de cuota.

## [1.1.4] - 2026-11-12

### Corregido

- **B-ADV-0048** — Hades puede entregar un rechazo formal desde una reserva. Artemisa recibe la investigación técnica asignada al cierre y, si agota su cuota, retoma el mismo encargo al relanzar.

## [1.1.3] - 2026-11-11

### Corregido

- **B-ADV-0046** — El bucle conserva los pasos completados al encontrar una fila de métricas dañada. Los productores serializan sus escrituras y `--recuperar-metricas` guarda una copia íntegra antes de recuperar el registro.

- **B-ADV-0044** — El orquestador acota las revisiones técnicas pendientes aunque cada intento confirme otra nota de diagnóstico. Un retorno erróneo solo permite cerrar el desarrollo con una aprobación vigente sobre el producto.

## [1.1.2] - 2026-11-11

### Corregido

- **B-ADV-0039** — Las cuotas de reservas de Hades conservan su historial sin detener pasos completados por otro proveedor; una revisión aún pendiente informa su proveedor y modelo reales.

- **B-ADV-0036** — El cierre cuenta las recaídas por comprobación y causa. Tras tres en difícil, Hades revisa los arreglos y sus evidencias. Solo abre una pregunta humana cuando identifica la intervención necesaria.

- **B-ADV-0033** — El detector conserva el destino antes de recortar la evidencia, admite etiquetas Markdown y prioriza la última declaración de salida sobre la última de la tarea.

- **B-ADV-0040** — Hades continúa por sus reservas autorizadas ante suscripción de Claude deshabilitada, incluido el diagnóstico sin punto final y con sufijo explicativo, respeta perfiles estrictos y conserva la revisión pendiente sin preguntas nuevas. La recuperación del WIP espera al trabajo ajeno y preserva los bytes del parche en Windows.

- **B-ADV-0034** — Responder preguntas del orquestador desde CLI local sin Telegram, compartiendo validación, persistencia e incorporación con el gateway y respetando dependencias.

- **B-ADV-0032** — Los arneses se aíslan en una sesión POSIX para terminar también sus descendientes al vencer el timeout o la gracia tras JSON. Los timeouts no finitos recuperan el valor seguro por defecto. La supervisión continúa tras salir el padre o recibir EOF, y la desactivación explícita prevalece sobre el entorno. En Windows, un Job Object asignado antes de reanudar el arnés permite terminar los descendientes aunque el padre ya haya salido.
- **B-ADV-0037** — El preflight, Telegram y la API de publicación bloquean el cierre con revisiones formales pendientes o rechazadas e indican cómo reanudarlas. El selector distingue parches; las métricas mantienen su agrupación histórica.

## [1.1.1] - 2026-11-10

### Corregido

- **B-ADV-0035** — La limpieza del test de orquestación en fondo comprueba fallos de taskkill y espera de forma acotada la salida del proceso temporal.
- **B-ADV-0032** — Evitar bloqueos del orquestador cuando un arnés emite su resultado pero no cierra el proceso.
- **B-ADV-0033** — Enrutar los hallazgos de Hades destinados al especificador sin crear bloqueos humanos falsos.

## [1.1.0] - 2026-11-07

### Añadido

- **T-ADV-0032** — Coordinador compartido de chequeos de calidad y release (`chequeos.py`): catálogo honesto por disponibilidad y resultado, plan explicable con origen, identidad compuesta de evidencia, coordinación concurrente entre CLI, gateway, agentes y worktrees, precedencia del último resultado real con registro de intermitencias, caché por comprobación y reutilización de preflight en el worktree integrado respetando `release.restricciones`.

### Corregido

- **B-ADV-0030** — Adaptados tests de regresión de orquestación (`test_orquestar.py`) para abastecer las llamadas sucesivas a `firma()` en turnos con espera de cuota y verificar que los pasos completados con progreso no acumulan reintentos indebidos tras B-ADV-0027.

- **B-ADV-0028** — `/estado` en Telegram desglosa por separado tareas y bugs de la versión abierta, agrupando variantes numéricas por `vkey`.

- **B-ADV-0024** — El gateway clasifica las marcas de cuota sin hora como supuestas de 300 s mediante `fallo_cuota`, permite su sondeo periódico con `configuraciones_con_cuota`, registra la recuperación tras éxito y avisa de falta de créditos una sola vez por episodio.

- **B-ADV-0027** — `reintentos_acumulados` no promueve indebidamente en tareas multiturno con progreso o aprobación de Hades y respeta las bajadas manuales de dificultad en Markdown reseteando contadores.

- **B-ADV-0026** — Preguntas humanas persistentes y accionables por Telegram, aislamiento del trabajo bloqueado y continuación de tareas independientes; respuestas incorporadas entre pasos y reanudación respetando parada manual.

- **B-ADV-0025** — `/cerrar` y `/release` comparten validaciones y publicación en `release_tools`, con preflight aislado y push atómico de main y la etiqueta solicitada.

- **B-ADV-0023** — Tras un bloqueo local, Clio resuelve los cambios pendientes o se conservan en stash con aviso antes de seguir con otra tarea, también en la misma rama; si no queda limpio, el bucle para.

- **B-ADV-0029** — Las reservas del bucle conservan su arnés al usar `--harness`; comandos, sesiones, cuotas y métricas usan el perfil efectivo, sin reutilizar la sesión de otro arnés.

## [1.0.0] - 2026-10-27

### Añadido

- **T-ADV-0023** — `/cerrar vX.Y [confirmo]` desde Telegram: resumen de la revisión, cierre no interactivo con push atómico y etiqueta anotada, y relanzamiento del bucle.
- **T-ADV-0025** — Limpieza de deuda menor de v0.3 a v0.6 en utilidades comunes del bucle y del gateway.
- **T-ADV-0031** — Perfil de arnés, modelo y esfuerzo fijado por tarea o bug (único o por rol), con reservas y aviso, modo `estricto`, validación del backlog y alta desde Telegram.
- **T-ADV-0024** — Registro por proyecto del gateway en Inicio de Windows mediante `adevv telegram --autoarranque on|off|estado`, ejecución oculta y diagnóstico de arranques inválidos.
- **T-ADV-0022** — Formato y lint por tarea sobre el delta Git estable, comandos explícitos o deducción conservadora y evidencia reutilizable por Hades.
- **T-ADV-0026** — Reservas conversacionales de Telegram por cuota o fallo de arranque, continuidad de sesiones propias, retorno al titular y diagnóstico por modelo con cuotas compartidas.
- **T-ADV-0030** — Token ambiental de Telegram como respaldo solo para avisos; el gateway requiere token definido en el `.env` del proyecto.

### Corregido

- **B-ADV-0022** — `/cerrar` y las altas por Telegram usan el bucle vivo y no un PID huérfano, las métricas ya no copian la salida de las verificaciones, un único helper reescribe el frontmatter y `/estado` indica el motivo real de la espera.
- **B-ADV-0021** — Volver atrás con bucles en marcha hacia un motor sin recarga ya no lo mata en silencio: se avisa.
- **B-ADV-0019** — Las pruebas ya no envían avisos reales a Telegram con el token del entorno.
- **B-ADV-0017** — El gateway conserva `telegram.log` y no acumula `--root` repetidos tras recargar de versión.
- **B-ADV-0016** — `espera_cuota()` reconoce «Resets in 56h48m9s» y no vuelve a probar el modelo agotado cada 30 minutos.
- **B-ADV-0014** — Las dependencias inválidas del backlog se devuelven a Cronos en vez de parar el bucle.
- **B-ADV-0010** — Suite verde al cerrar v1.0: patrón prohibido en `telegram_gateway.feature` y `/status` con PID simulado.
- **B-ADV-0015** — Los cambios sin commitear ya no paran el cambio de rama: Clio los resuelve y, si no puede, se guardan en un stash con aviso.
- **B-ADV-0020** — Comprobación de cuotas supuestas al relanzar y por intervalo, aviso de créditos por episodio y `--cuota-reset` sin borrar histórico, con recuperación de esperas y origen visible en estado/agentes.
- **B-ADV-0013** — Recuperación por perfil de los análisis sin progreso, aislamiento por paso y argumento, continuidad local y conservación de intentos en recarga.
- **B-ADV-0012** — Bloqueo local de tareas sin progreso tras agotar promociones, con diagnóstico persistido, aviso y continuidad de tareas independientes.
- **B-ADV-0009** — Instalación inmediata con bucles en marcha, conservación de versiones existentes y copias globales diferidas hasta que terminen los bucles, también con `--forzar`. La versión nueva se adopta mediante la recarga cooperativa existente.
- **B-ADV-0011** — Reintentos acotados por perfil ante fallos del arnés en pasos, reservas y diagnóstico final con cola de salida, conservando cuota y progreso commiteado.
- **B-ADV-0007** — Las pruebas de `test_cli_commands` ya no arrancan un gateway de Telegram real con el token del entorno.
- **B-ADV-0006** — Recuperación automática de la suite roja al cerrar la versión: bug reutilizable con salida del fallo, promoción de dificultad y parada tras tres arreglos fallidos en dificil.
- **B-ADV-0005** — Continuidad con reservas cuando falta el ejecutable en pasos, agentes y conversación de Telegram; evento filtrable `arnes`, métricas sin consumo y conservación de cuota previa.

## [0.6.1] - 2026-10-26

### Corregido

#### General
- **B-ADV-0008** — La nota del prompt para el repositorio fuente de Adevv se lee como una restricción a skills/, agents/ y workflows/

## [0.6.0] - 2026-10-26

### Añadido

#### General
- **T-ADV-0021** — Salto de configuraciones con cuota agotada vigente en agente() y exclusión de rebotes sin cuota en hades_llamadas

### Corregido

#### General
- **B-ADV-0003** — Aislamiento de iniciar_gateway en tests de bucle, PATH de usuario en subprocesos y colisión 409 en gateway.py
- **B-ADV-0004** — Fallo de reanudación codex exec resume por flag --sandbox y doble conteo de tokens cacheados en codex

## [0.5.0] - 2026-10-24

### A?adido

#### General
- **T-ADV-0018** ? Auto-recarga autom?tica del bucle y del gateway de Telegram al cambiar la versi?n activa de Adevv
- **T-ADV-0019** ? Firma con la versi?n de Adevv al pie de todos los mensajes de Telegram
- **T-ADV-0020** ? Comando independiente /agentes (--agentes) con porcentaje de cuota consumida por modelo y limpieza de /estado

## [0.4.0] - 2026-10-23

### Añadido

#### General
- **T-ADV-0013** — Comando de métricas (`adevv metrics` / `adevv orquestar --metricas`) con tabla por versión, exportación CSV y coste estimado de API
- **T-ADV-0014** — Mostrar agentes configurados para la tarea actual y estado de cuota en `/estado`
- **T-ADV-0015** — Control remoto del bucle (`/lanzar`, `/parar`) y consulta de `/metricas` desde Telegram
- **T-ADV-0016** — Ejecución en segundo plano de `adevv telegram` (`--fondo`, `--parar`) y auto-arranque desde `orquestar`
- **T-ADV-0017** — Canal limpio de prompts en `--agente` (`--prompt` y limpieza automática de temporales)

### Corregido

#### General
- **B-ADV-0002** — Ajustes menores transversales v0.3: coexistencia de clave `telegram` en `orchestration.json` y marca `sin_cuota` en intento intermedio de paso

## [0.3.0] - 2026-10-23

### Añadido

#### General
- **T-ADV-0010** — Modelos de reserva ante agotamiento de cuota en pasos y subagentes
- **T-ADV-0011** — Subida automática de dificultad de la tarea tras más de 2 reintentos
- **T-ADV-0012** — Conversación libre con continuidad de hilo en el gateway de Telegram

## [0.2.0] - 2026-10-23

### Añadido

#### General
- **T-ADV-0008** — Continuidad de hilo en revisiones de Hades por tarea y reanudación tras espera de cuota
- **T-ADV-0009** — Clasificación de dificultad al crear tareas/bugs y selección de agente/modelo por dificultad

## [0.1.0] - 2026-10-23

### Añadido

#### General
- **T-ADV-0001** — Publicación de versiones sin contenido interno
- **T-ADV-0002** — Instalación y sincronización con los arneses
- **T-ADV-0003** — Adevv desde cualquier proyecto sin rutas
- **T-ADV-0004** — Actualización automática de versiones publicadas
- **T-ADV-0005** — Migración de proyectos con submódulo
- **T-ADV-0006** — Triaje por subfase y alcance sin doble validación en desarrollo y revisión
- **T-ADV-0007** — Detección y espera de cuota agotada en subagentes (--agente)

### Corregido

#### General
- **B-ADV-0001** — Corrección transversal v0.1: resolución de rutas en sync, aislamiento de suite, lista blanca en versions y evaluar_tabla pura
