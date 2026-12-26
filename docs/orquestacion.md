# Orquestación Adevv

Vista general del motor ligero de orquestación (`skills/orquestar/orquestar.py`).

## Validación del repositorio de Adevv

En la raíz de Adevv, ejecuta `python -m tests.suite` para comprobar el proyecto.
El comando descubre la colección de `unittest` y la reparte entre un máximo de
catorce procesos. Muestra las omisiones por plataforma y devuelve un código de error
si falla una prueba o si la colección está vacía o incompleta. Para investigar
un fallo de orden o de aislamiento, reproduce la colección en serie con
`python -m unittest discover -s tests`. Cada proyecto consumidor conserva su
propio comando en `validation.command`.

## 1. Principios del motor

1. **Estado puro desde disco (`estado`)**: deduce el siguiente paso inspeccionando `docs/requirements/`, el backlog en `docs/plan/`, la rama `release/vX.Y` (o `hotfix/vX.Y.Z`) y los informes en `docs/review/`.
2. **Modelos, dificultad y reservas (`perfiles.py`)**: cada rol (`atenea`, `artemisa`, `hades`, `clio`, `cronos`) resuelve su arnés, modelo y esfuerzo según la `dificultad` (`sencilla` | `media` | `dificil`) o el `perfil` explícito de la ficha, probando `reserva` en orden ante cuota agotada, arnés ausente o acceso por suscripción deshabilitado.
3. **Revisión independiente**. El motor invoca a Hades directamente para `revisar-plataforma`, `revisar-tarea` y `revisar-version`. Solo puede registrar una exención `N/A` motivada si la ficha pasa de `planned` a `completed` en el mismo paso y todos los cambios quedan fuera de las superficies críticas. Puedes definir esas rutas en `execution.critical_paths` de `orchestration.json`. Si la entrega cambia esas reglas, retoma trabajo parcial, corrige un rechazo o repara la suite, Hades debe revisarla.
4. **Caché de verificación por `huella_producto`**: `adevv orquestar --verificar "<cmd>"` y la suite de cierre de versión se indexan por la huella de los ficheros de producto (ignorando `docs/plan/` y `docs/review/`), evitando reejecutar la suite tras commits documentales.

Al cerrar una versión, el bucle revisa primero los manuales, tutoriales y guías que pueden verse afectados por el cambio. La revisión incluye documentos ausentes del diff y guarda el dictamen con la huella del producto. Si aparecen correcciones, el bucle crea tareas de esa versión y vuelve al cierre cuando las haya resuelto. La publicación exige un dictamen vigente sin correcciones.

5. **Tope corto y bloqueo limpio**: si un ítem acumula `--reintentos` intentos sin progreso (2 por defecto), pasa a `status: blocked` con diagnóstico claro en lugar de ciclar indefinidamente.
6. **Convergencia y continuidad por ficha**: Artemisa y Hades conservan sus propios hilos mientras trabajan en la misma ficha, incluso al relanzar el bucle sobre el mismo commit. Si cambia o se pierde el modelo/sesión, se informa y se abre un hilo nuevo. Después de tres rechazos por defecto (`--reintentos` + 1), un evaluador independiente (`evaluador` en `orchestration.json`, Astra alto por defecto, reserva Neón alto) puede aceptar con pruebas pertinentes vigentes en verde, orientar una única corrección adicional o detener la ficha con una razón concreta. Su dictamen queda separado del de Hades. Las decisiones finales se muestran en el chat de ejecución y se notifican por Telegram si está configurado.

7. **Métricas append-only**: pasos, invocaciones a roles, verificaciones y eventos de cuota quedan registrados en `orquestar_metricas.jsonl` (`adevv metricas`, `adevv agentes`).

### Trabajo en la copia principal

Los agentes se turnan en la raíz del proyecto. La rama `release/` o `hotfix/` debe coincidir con `project.version` de `task_config.yaml`. Por ejemplo, `release/v1.3` corresponde a `v1.3.0`. Un parche como `v1.3.1` requiere la versión completa en la rama. Las fichas futuras esperan su turno.

| Comando | Comprobación local |
|---|---|
| `adevv comprobar T-DEM-0007` | La ficha existe y pertenece a la versión activa. |
| `adevv comprobar` | La rama y las fichas con versión modificadas fuera del bucle coinciden con la versión activa. |
| `adevv comprobar --abrir v1.4` | Desde `main`, comprueba el cierre anterior y los pendientes anteriores a v1.4. |
| `adevv fichas-pendientes v1.3.0` | Enumera trabajo pendiente hasta esa versión y revisiones que faltan para cerrarla. |

Los comandos devuelven un código distinto de cero ante un bloqueo. Si falta una ficha del índice o del último commit, o Git la oculta, revisa la ruta indicada y recupera la copia completa antes de reanudar. Conserva los cambios y la asignación de los pendientes hasta que se decida qué hacer con ellos. El flujo ordinario no recorre otros worktrees ni busca fichas en el historial.

### Entrega individual y dictámenes

Si ejecutas `adevv orquestar --agente artemisa --prompt "Resuelve T-DEM-0007"`, el estado `completed` indica que la implementación terminó. El código de salida del agente solo indica cómo acabó su invocación. Sin dictamen válido ni exención, la revisión queda pendiente y bloquea el cierre. Comprueba las ediciones con `git status`, confirma la entrega local y reanuda `adevv orquestar`. El selector prioriza `revisar-tarea` antes de empezar otra ficha. Si Hades rechaza la entrega, el bucle devuelve los hallazgos a desarrollo.

El informe actual está en `docs/review/code_reviews/<ID>-code-review.md`. El motor registra la fecha, la ficha, la huella del producto y, cuando revisa un commit del bucle, su referencia. Al sustituir un dictamen, conserva la ronda anterior en `historial/` junto al informe. Si invocas a Hades antes de completar la ficha, guarda la revisión de avance en `historial/<ID>-code-review-avance-*.md`. La entrega final sigue pendiente de revisión.

Si la entrega ya tiene una revisión válida o una exención, Artemisa rechaza una segunda implementación individual sobre esa ficha. Registra el trabajo adicional en una nueva ficha. Las anotaciones administrativas conservan el dictamen y la limpieza del historial es manual.

Tanto `/release` como `/cerrar` exigen un dictamen de arquitectura válido. El resumen de versión enlaza al informe en `docs/review/versions/<versión>-arquitectura.md`. Si falla la suite de cierre, la revisión transversal debe cubrir la última reparación. Las pruebas siguen vinculadas a la huella del producto.

Ante una incoherencia, consulta `adevv orquestar --estado` o `adevv fichas-pendientes <versión>`. Si un informe identifica otra ficha, conserva los dos trabajos y comprueba su ubicación. Para recuperar un informe perdido, busca primero en `historial/`. Solo ante una incidencia o petición expresa, consulta `git log --all --oneline -- docs/review/code_reviews/T-DEM-0007-code-review.md` y examina el contenido con `git show <commit>:docs/review/code_reviews/T-DEM-0007-code-review.md`. Contrasta la ficha y la referencia antes de recuperar una copia en una ruta libre. Revisa también los archivos `.pendiente` que haya señalado el motor. Evita sobrescribir ediciones locales y vuelve a comprobar el cierre.

### Avisos y aprobaciones

Registra en la ficha el cambio, su motivo y responsable. Por ejemplo, «Artemisa ajustó la prioridad para resolver primero la dependencia». Los cambios operativos siguen su curso.

Si una decisión dentro del objetivo es delicada, dudosa, cambia requisitos o añade algo no pedido, explícala en el chat y envía un aviso. El agente continúa sin esperar respuesta. Las mejoras ajenas al objetivo quedan como propuestas.

```sh
adevv orquestar --avisar T-DEM-0007 "Guardo las fechas en UTC" "Evita ambigüedades al cambiar de hora"
```

El bucle solicita permiso antes de abrir una versión desde `main`. Para otras excepciones, el agente solicita o consulta la decisión con la misma orden y el mismo texto de acción.

```sh
adevv orquestar --aprobacion v1.4 abrir
adevv orquestar --aprobacion T-DEM-0007 "reasignar de v1.4 a v1.5"
adevv orquestar --aprobacion v1.4 "cerrar y publicar"
```

Cada solicitud aparece en la salida local y en `adevv orquestar --preguntas` mientras siga pendiente. El agente la traslada al chat de origen. Si usas Telegram, el motor también envía la solicitud a los usuarios configurados. Si filtras eventos en `telegram.eventos`, incluye `aviso` para información y `bloqueo` para solicitudes. El motor reenvía los mensajes de agentes aislados al terminar su invocación.

Responde una vez en el chat de origen, con `adevv orquestar --responder Q-0001 sí` o con `/responder Q-0001 sí` en Telegram. También puedes responder `no`. Cada Q-ID conserva su primera decisión. Si el usuario ya decidió expresamente en el chat, el agente puede registrar esa decisión al hacer la consulta con `--decision sí` o `--decision no`.

Si una ficha pasa de v1.4 a v1.5 y vuelve a v1.4, moverla de nuevo a v1.5 requiere otra aprobación. Si falla la lectura de `orquestar_preguntas.json`, la operación queda detenida. Recupera el acceso al registro original y consulta `--preguntas` antes de responder.

Solo el código 0 de `--aprobacion` autoriza la acción indicada. La consulta no edita la ficha ni ejecuta la operación. Tras aprobar una apertura, relanza el bucle. Ante una denegación, añade `--renovar` únicamente si el usuario vuelve a plantear esa excepción. Para cerrar y publicar desde Telegram, `/cerrar v1.4 confirmo` registra la decisión y ejecuta el cierre sujeto a las comprobaciones habituales.

### Perfiles estrictos por ficha

Consulta los modelos y esfuerzos efectivos de desarrollo y revisión con `adevv orquestar --perfil-ficha ID`. La consulta no invoca agentes. En un perfil por rol, `perfil.estricto: true` vale para todos los roles fijados en esa ficha. Si un perfil estricto no está disponible, Adevv no cambia a una reserva ni escala el perfil. Las métricas separan `perfil_solicitado` del arnés, modelo y esfuerzo con que se lanzó cada intento.

### Permisos y commits del bucle

Desde la 1.3.11 el motor entrega las instrucciones al agente junto con su mandato. El agente trabaja en el directorio del proyecto, deja los archivos sin preparar y devuelve el control a Adevv. La misma política se aplica a los roles manuales y a cada reserva. El comando manual `--agente` deja la confirmación en manos de quien lo invoca.

| Lanzador | Política |
| --- | --- |
| Codex | `workspace-write`, sin aprobaciones interactivas y sin red para los comandos del sandbox. En Windows, Adevv indica `windows.sandbox="elevated"` al iniciar y reanudar para conservar la escritura sin cargar la configuración personal. |
| Antigravity (`agy`) | `--sandbox` con reglas de sesión que deniegan ejecución fuera del sandbox, MCP y escritura en Git. |
| Claude Code | `--restricted` y `dontAsk`, con herramientas de consulta y edición de archivos. No dispone de terminal para ejecutar pruebas. |
| Gemini CLI y Cursor | Sin política de aislamiento implementada. El motor informa del bloqueo o prueba una reserva compatible si el perfil lo permite. |

Usa `adevv orquestar --perfil-ficha ID` para comprobar los perfiles. `aislamiento_disponible` indica si Adevv tiene una política para el lanzador. La CLI instalada debe admitir esas opciones. La conversación de Telegram conserva su política de solo lectura.

Antes de invocar el agente, el motor comprueba la rama, el commit de partida y el estado del repositorio. Usa un árbol de trabajo dedicado al bucle. Mientras haya un paso en curso, no edites ese mismo árbol porque Git no identifica al autor de cada edición sin confirmar.

Al terminar, Adevv comprueba la ficha y las rutas cambiadas. Rechaza enlaces, secretos reconocibles por el nombre, cambios en otras fichas maestras o informes durante desarrollo y modificaciones del índice. Ejecuta Ruff sobre los archivos Python modificados si está disponible y comprueba el diff preparado. El commit local incluye las rutas validadas. El motor verifica el padre, las rutas y el estado final, y registra el hash en las métricas. Las revisiones solo pueden confirmar sus informes.

Si el paso se detiene, consulta `git status`, `git diff` y `git diff --cached`. Revisa las ediciones pendientes y completa o aparta el trabajo antes de relanzar. Un error del arnés con ediciones pendientes detiene las reservas. No se publica nada durante la entrega.

El aislamiento del agente no convierte todo el proceso de Adevv en un entorno aislado. El motor sigue ejecutando Git local, los hooks del repositorio y la suite de cierre configurada por el proyecto. Ejecuta el bucle en proyectos de confianza y comprueba su configuración de validación.

## 2. Flujo del bucle

```mermaid
flowchart TD
  idea(["requirements.md"]) --> req["ciclo-requisitos"]
  req --> pp["platform-plan"]
  pp --> rp["revisar-plataforma (Hades directo)"]
  rp --> wp["work-plan"]
  wp --> permiso{"¿Apertura aprobada?"}
  permiso -- sí --> sv["start-version vX.Y"]
  permiso -- no --> pausa["Esperar decisión antes de abrir"]
  sv --> sel{"¿Hay alguna ficha completed<br/>sin dictamen válido ni exención<br/>N/A registrada por el motor?"}
  reanudar(["Reanudar el bucle en vX.Y<br/>tras una entrega individual u otra pausa"]) --> sel
  sel -- sí --> rt["revisar-tarea (Hades)"]
  rt --> sel
  sel -- no --> elegible{"¿Hay fichas elegibles en vX.Y?"}
  elegible -- sí --> td["task-dev / bug-fix (Artemisa)"]
  td --> entrega["Artemisa marca completed<br/>El motor confirma la entrega local"]
  entrega --> sel
  elegible -- no --> bloqueo{"¿Quedan fichas bloqueadas<br/>o en espera?"}
  bloqueo -- sí --> parar["PARAR por bloqueos"]
  bloqueo -- no --> doc["revisar-documentacion (Hades)<br/>si falta un dictamen vigente sin correcciones"]
  doc -- con correcciones --> altas["Crear fichas en vX.Y"]
  altas --> sel
  doc -- sin correcciones --> rv["Verificar la suite y ejecutar<br/>revisar-version (Hades)"]
  rv -- aprobada --> hum["PARAR con vX.Y terminada (/release)"]
```
