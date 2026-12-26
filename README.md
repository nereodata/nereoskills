# 🤖 Adevv — AI Agent Workflows & Skills

Este repositorio centraliza los **agentes**, **skills** y **workflows** reutilizables para herramientas de IA (Claude Code, Cursor, Antigravity, etc.) que siguen el estándar **Issue-as-Code distribuido v3.0**.

La arquitectura separa **conocimiento** (skills) de **ejecución**: las skills definen procesos, criterios y playbooks. Artemisa y Hades trabajan secuencialmente sobre la misma carpeta y rama del proyecto, conservando sus hilos independientes durante cada ficha. Tras varios rechazos, un evaluador independiente reconsidera el enfoque y decide si la entrega es suficiente, necesita una corrección concreta o requiere intervención humana.

---

## 🚀 Instalación y sincronización global

Instala el ejecutable de Adevv para tu usuario y sincroniza las instrucciones globales de Claude Code, Codex y Antigravity.

```bash
python -m pip install --user --upgrade git+https://github.com/nereodata/nereoskills.git@v1.5.3
adevv instalar
```

> Si usas `uv`, sustituye la orden de pip por `uv tool install --force git+https://github.com/nereodata/nereoskills.git@v1.5.3`.
> Si `adevv` no está en tu PATH, añade el directorio de scripts de usuario de Python (`%APPDATA%\Python\Python312\Scripts` en Windows o `~/.local/bin` en Linux/macOS).

**Si vienes de una versión anterior a 1.5.3**, actualiza primero el ejecutable con pip o uv como se indica arriba, aunque `adevv --version` ya muestre el motor 1.5.3. Si aún tienes un motor anterior, ejecuta `adevv actualizar 1.5.3`. Termina con `adevv instalar` cuando ya no haya bucles activos y reinicia las sesiones de los arneses. Comprueba con `adevv comprobar --help` que el ejecutable reconoce la validación de fichas. El actualizador del motor por sí solo no sustituye la CLI que instaló pip o uv. Las CLI antiguas pueden omitir reglas al reanudar una sincronización aplazada.

Al ejecutar `adevv instalar`:
1. Comprueba si existe una versión publicada superior en el origen y la actualiza automáticamente.
2. Sincroniza las skills, agentes y workflows en las carpetas globales confirmadas de cada arnés detectado (`~/.claude`, `~/.codex`, `~/.gemini/config`).
3. Instala las [reglas de desarrollo por ficha](adevv/reglas_globales.md) en las instrucciones globales de cada arnés. También las sincroniza al actualizar Adevv.
4. Registra huellas SHA-256 de los archivos instalados y del bloque de reglas para proteger tus instrucciones personales.

### Reglas para los chats directos

Una instalación por usuario basta para los proyectos que tienen `task_config.yaml` en la raíz. Adevv no añade archivos a cada repositorio. Al abrir una sesión nueva, la regla pide al agente leer la skill correspondiente aunque la petición esté en lenguaje natural. Si pides «registra este bug y corrígelo», el agente debe usar `bug-add`, pasar a `bug-fix` y ejecutar `adevv comprobar <ID>` antes de editar. En `main` puede registrar la ficha y debe detener el desarrollo. Las excepciones requieren autorización expresa. Estas instrucciones guían al agente y no cambian los permisos de escritura del sistema operativo.

| Arnés | Archivo global predeterminado |
|---|---|
| [Codex](https://developers.openai.com/codex/guides/agents-md/) | `~/.codex/AGENTS.md` o `AGENTS.override.md` si ya contiene instrucciones |
| [Claude Code](https://code.claude.com/docs/en/memory) | `~/.claude/CLAUDE.md` |
| [Antigravity](https://antigravity.google/docs/rules/) | `~/.gemini/GEMINI.md` |

Con perfiles personalizados se usa `CODEX_HOME`, `CLAUDE_HOME` (o `CLAUDE_CONFIG_DIR`) o `AGY_HOME` como carpeta del archivo. Escribe tus preferencias fuera del bloque delimitado por `<!-- adevv:inicio -->` y `<!-- adevv:fin -->`. Si el bloque está editado, incompleto o duplicado, `adevv instalar` indica el archivo en conflicto y lo conserva incluso con `--forzar`. Guarda lo que quieras mantener fuera del bloque, retira solo el bloque conflictivo y repite la instalación.

En la versión 1.5.3 los commits locales se hacen sin pedir aprobación tras validar la rama y la ficha. Enviar cambios al remoto con `git push`, abrir o cerrar una versión y publicarla requieren autorización expresa.

### Actualizaciones y sincronización pendiente

Las actualizaciones, también `adevv actualizar X.Y.Z`, se instalan aunque haya bucles en marcha. Cada versión ocupa su propia carpeta y las versiones existentes se conservan sin sobrescribir. Los motores desde v0.5 toman la versión activa al terminar su paso actual; el gateway la toma entre vueltas de polling. Desde v1.0.0 solo recargan si el destino es de v0.5.0 o posterior y acepta sus opciones; si no (por ejemplo, al volver atrás a una versión anterior), siguen con su versión, conservan su PID y avisan una vez en su log y por Telegram de que hace falta reiniciarlos. Los motores anteriores requieren reinicio manual, según el aviso de actualización; al volver atrás a una versión anterior a v0.5.0, los de v0.5.0 a v0.6.1 se detienen al terminar su paso.

Mientras haya bucles activos, Adevv aplaza la sincronización de reglas, skills y agentes, incluso con `adevv instalar --forzar`. El motor puede instalarse y recargarse durante la espera. Una vez detenidos los bucles, `adevv --version` fuera de un paso reintenta la sincronización si detecta algún arnés desfasado. Un conflicto en otra skill puede impedir ese reintento. Reinicia las sesiones cuando las copias estén sincronizadas.

### Cómo comprobar la vuelta a 1.5.2

Tras ejecutar `adevv actualizar 1.5.2`, el motor puede mostrar la versión 1.5.2 mientras el agente sigue haciendo commits sin pedir aprobación. La CLI 1.5.3 solo retira los bloques globales que coinciden con la huella guardada para cada perfil. Si varios perfiles del mismo arnés comparten `ADEVV_HOME`, la skill `commit` de 1.5.3 puede seguir en conflicto incluso después de retirar el bloque y ejecutar `adevv instalar` en cada perfil.

Detén todos los bucles y repite estos pasos **en cada perfil** antes de reanudar los chats.

1. Ejecuta `adevv --version`. Comprueba la versión del motor y el estado de cada arnés.
2. Si ves conflictos o copias pendientes de sincronizar, ejecuta `adevv instalar` **sin `--forzar`** para aplicar los cambios seguros. Revisa los archivos que sigan en conflicto y conserva tus cambios personales al resolverlos.
3. Comprueba que el archivo de instrucciones globales ya no contiene el bloque entre `<!-- adevv:inicio -->` y `<!-- adevv:fin -->`. Abre la copia de `skills/commit/SKILL.md` del perfil y verifica que vuelve a pedir aprobación antes de hacer un commit local.

---

## 🏗️ Arquitectura: Agentes + Skills

### Agentes — El Equipo

| Agente | Rol | Modelo | Skills que usa | Uso en `task-dev`/`bug-fix` |
|--------|-----|--------|---------------|------------------------------|
| **Atenea** | Analista — Define, diseña la arquitectura, planifica y decide | Opus / Argon | ciclo-requisitos, platform-plan, work-plan, start-version, revisar-producto | Pasos de análisis de `/orquestar` |
| **Artemisa** | Desarrolladora — Implementa con autonomía hasta dejar cheques y tests en verde | Configurable | task-dev, bug-fix | Pasos `task-dev`/`bug-fix` de `/orquestar` |
| **Hades** | QA — Juez independiente post-verde y de arquitectura | Opus / Argon | review-design, review-code | **Delegado (aislado)** |
| **Cronos** | Gestor de tareas — Controla el ciclo de vida del backlog | Flash / Sonnet | task-add, bug-add | Manual / altas |
| **Clío** | Documentalista — Registra cambios, documentación y commits | Flash / Sonnet | manage-docs, commit | Manual / árbol sucio |

### Quién revisa qué

| Revisión | Cuándo | Mira |
|---|---|---|
| `review-design` | Plan de plataforma y cambios arquitectónicos | Arquitectura y decisiones (`DEC-xx`); nunca código |
| `review-code` | Tras la entrega de una ficha sin dictamen válido ni exención `N/A` registrada por el motor (`revisar-tarea`) y al cierre de versión (`revisar-version`) | Código, pruebas, seguridad y conformidad |
| `revisar-producto` | Al cerrar versión (opcional) o a mano | El producto en uso: utilidad, diseño y usabilidad; propone mejoras con destino y el usuario decide |

Cada 🟡/🔵 lleva un destino: `resolver` (ahora), `registrar` (bug de deuda, fuera de versión) o `descartar`. Cada 🔴/🟠 lleva quién lo resuelve: `desarrollador`, `especificador` o `humano` (solo recursos externos); el orquestador se lo envía y el resto del trabajo sigue.

### Flujo de Desarrollo Autónomo (`task-dev` / `bug-fix`)

1. **Artemisa** retoma el trabajo previo si lo hay, implementa el cambio, actualiza la documentación afectada y verifica el resultado con `adevv orquestar --verificar`. Marca la ficha como `completed` y deja los cambios sin preparar.
2. **El motor** valida los cambios, registra una exención `N/A` motivada cuando procede y crea el commit local de la entrega.
3. **El selector** da prioridad a `revisar-tarea` si falta un dictamen válido y el motor no ha registrado una exención. La revisión pendiente bloquea el cierre de la versión. Si Hades rechaza la entrega, Artemisa recibe los hallazgos para corregirlos.

En una [entrega individual](docs/orquestacion.md#entrega-individual-y-dictámenes) con `adevv orquestar --agente artemisa --prompt "Resuelve T-DEM-0007"`, `completed` solo indica que terminó la implementación. Comprueba los cambios con `git status` y `git diff`, crea el commit local y ejecuta `adevv orquestar` para reanudar la revisión antes de empezar otra ficha.

### Orquestador (`/orquestar`)

Cada ficha conserva el cambio, su motivo y responsable. Ante decisiones delicadas dentro del objetivo, el agente envía un aviso informativo y continúa. Si falta un recurso externo, `adevv orquestar --preguntar <ID> "<pregunta>"` bloquea una ficha abierta hasta recibir respuesta. Las preguntas y respuestas dejan intactas las fichas cerradas. Si falla la escritura al reactivar una ficha, corrige el problema y repite `adevv orquestar --responder <Q-ID> "<respuesta>"` con el mismo Q-ID.

Abrir o cerrar una versión, publicar o reasignar una ficha requiere una decisión explícita. Consulta `adevv orquestar --preguntas` y responde en el chat de origen, con `adevv orquestar --responder Q-0001 sí` o con `/responder Q-0001 sí` en Telegram. Basta una respuesta. Si respondes `no` o no contestas, la acción queda sin ejecutar. Tras aprobar una apertura, relanza el bucle. Consulta los [ejemplos de avisos y aprobaciones](docs/orquestacion.md#avisos-y-aprobaciones).

Las cuotas con hora de recuperación se respetan; las respuestas sin hora y los errores de créditos permiten comprobar el trabajo pendiente al relanzar y cada 300 segundos (`cuota_reintento_s` en `orchestration.json`). `adevv orquestar --cuota-reset [arnés[/modelo]]` recupera las marcas seleccionadas, o todas sin selector, conservando el histórico. Un bucle esperando cuota lo detecta en un máximo de 30 segundos. `--estado` y `--agentes` muestran si la marca es real o supuesta y su origen; los créditos generan un aviso específico una vez por episodio.

El bucle avanza desde los requisitos y el plan hasta la revisión de cada versión. Desde un arnés IA, `/orquestar` lanza `adevv orquestar` en segundo plano. Desde una terminal humana usa `adevv orquestar --fondo`. El motor deduce la fase del disco y resuelve las dependencias entre fichas. Configura los roles en `orchestration.json`. El [gateway opcional de Telegram](skills/telegram_gateway/SKILL.md) responde a `/estado`, vigila caídas y registra tareas y bugs sin versión.

---

## 📁 Estructura del Repositorio

```
├── agents/                # Agentes (Atenea, Artemisa, Hades, Cronos, Clio)
├── skills/                # Skills ligeras orientadas a guardarraíles
│   ├── task-dev/          # Ejecución autónoma de tareas
│   ├── bug-fix/           # Resolución autónoma de bugs
│   ├── review-design/     # Auditoría de arquitectura
│   ├── review-code/       # Auditoría conjunta post-verde (código + pruebas)
│   ├── manage-docs/       # Documentación minimalista y CHANGELOG
│   ├── commit/            # Commits semánticos
│   ├── task-add/          # Registro de tareas en backlog
│   ├── bug-add/           # Registro de bugs en backlog
│   ├── orquestar/         # Bucle autónomo de la idea al producto
│   ├── telegram_gateway/  # Telegram: /estado, /tarea, /bug, /responder, /desbloquear, /cerrar
│   ├── revisar-producto/  # Revisión funcional de una versión y propuestas de mejora
│   └── ...
├── workflows/             # Proxies para slash commands (/task-dev, /bug-fix, etc.)
└── README.md
```

---

## 🛠️ Integración en proyectos consumer

1. **Instalar Adevv** siguiendo la [instalación global](#-instalación-y-sincronización-global) de este documento.
2. **Sincronizar arneses**:
   ```bash
   adevv instalar
   ```
   Instala y sincroniza automáticamente las skills y agentes en los arneses de IA detectados (`.claude`, `.codex`, etc.) a nivel de usuario sin requerir submódulos ni enlaces en cada repositorio.
3. **Configurar `task_config.yaml`** en la raíz del proyecto para definir los prefijos y rutas del backlog del proyecto.
4. **Lanzar el bucle**:
   ```bash
   adevv orquestar
   ```

---

## 🔄 Guía de migración desde submódulo `.agents`

Para migrar proyectos consumidores que todavía utilizan el antiguo submódulo `.agents/` hacia la instalación desacoplada de Adevv, sigue estrictamente estos pasos en el orden indicado:

1. **Parar el bucle**:
   Ejecuta `/orquestar parar` o `adevv orquestar --parar` y espera a que el proceso termine y ya no exista el archivo `orquestar.pid`.
2. **Diagnosticar estado actual**:
   Ejecuta `adevv migrar` en la raíz del proyecto para auditar de forma segura y de solo lectura qué elementos quedan por migrar.
3. **Quitar el submódulo Git**:
   ```bash
   git submodule deinit -f .agents
   git rm -f .agents
   rm -rf .git/modules/.agents
   ```
   (en Windows PowerShell: `Remove-Item -Recurse -Force .git/modules/.agents`).
4. **Quitar enlaces y elementos locales**:
   Retira los enlaces simbólicos o junctions creados previamente en `.claude/skills`, `.codex/agents`, etc., así como elementos locales que oculten los distribuidos.
   > **⚠️ ADVERTENCIA CRÍTICA DE SEGURIDAD EN WINDOWS:**
   > Para retirar un enlace simbólico o junction **sin seguirlo ni borrar su contenido de destino**, utiliza siempre:
   > ```cmd
   > cmd /c rmdir <ruta_del_enlace_o_junction>
   > ```
   > **NUNCA utilices `Remove-Item -Recurse` (PowerShell) ni `rm -rf` (Bash) sobre un enlace o junction**, ya que en Windows seguirán el enlace y **borrarán recursivamente los archivos reales del destino** (como tu copia congelada o repositorio de agentes).
5. **Quitar o corregir `instructions` en `orchestration.json`**:
   Elimina o ajusta cualquier clave `instructions` que apunte a rutas `.agents/` para que los agentes utilicen las versiones instaladas globalmente.
6. **Actualizar adaptadores propios**:
   Si dispones de scripts personalizados en `scripts/` u otras carpetas que importaban directamente desde `.agents/`, adáptalos para invocar las herramientas globales mediante el CLI `adevv` (ej. `adevv orquestar`, `adevv release`, etc.).
7. **Borrar copias locales de Adevv**:
   Elimina cualquier carpeta clonada o congelada de Adevv que resida dentro del árbol del proyecto (carpetas distintas de la raíz que contengan `skills/orquestar/SKILL.md`).
8. **Diagnosticar hasta «Sin pendientes»**:
   Ejecuta nuevamente `adevv migrar` y repite los ajustes necesarios hasta que la salida concluya con `Sin pendientes` (o `Sin pendientes (N citas históricas).`).
9. **Registrar commit de migración**:
   ```bash
   git commit -m "chore: migración de submódulo .agents a adevv"
   ```
10. **Relanzar el bucle**:
    Ejecuta `/orquestar` o `adevv orquestar` para continuar con el desarrollo de forma desacoplada.

### Migración del propio repositorio de desarrollo de Adevv

Para migrar el propio repositorio fuente de Adevv (que utiliza una junction `.agents` hacia la copia congelada en `~/.adevv/congelado` durante la transición):
1. Parar cualquier bucle en marcha que esté corriendo desde la copia congelada (`adevv orquestar --parar`).
2. Instalar la versión publicada de Adevv (`adevv instalar`).
3. Quitar la junction `.agents` sin seguirla:
   ```cmd
   cmd /c rmdir .agents
   ```
4. Relanzar el bucle con `adevv orquestar`.
5. La copia congelada en `~/.adevv/congelado` solo debe borrarse cuando se confirme que ningún proceso ni arnés en el sistema la está utilizando.

### Orquestación ligera y calidad

Trabaja por turnos en la carpeta principal y en una sola rama de versión. Ejecuta `adevv comprobar <ID>` antes de retomar una ficha por separado o `adevv comprobar` para revisar cambios locales. Antes de abrir otra versión desde `main`, comprueba que la anterior esté integrada, etiquetada y sin trabajo pendiente.

Antes de publicar, el motor revisa también los manuales y tutoriales afectados que no se han editado. Registra las correcciones en la versión en curso y repite la revisión. La [guía de orquestación](docs/orquestacion.md) explica cómo se verifica la vigencia del informe.

- **Política ágil por defecto**: el motor inyecta `PROJECT.md` (o `POLITICA_BASE` si no existe) y ejecuta comprobaciones deterministas rápidas tras cada paso (`git status` limpio y `ruff` en los `.py` modificados).
- **Revisión independiente**. El motor invoca directamente a Hades en `revisar-plataforma`, `revisar-tarea` y `revisar-version`. Una entrega individual o un trabajo retomado pueden requerir revisión aunque el último cambio solo afecte a un manual. Para registrar una [exención `N/A`](docs/orquestacion.md#1-principios-del-motor), el motor exige, entre otras condiciones, que la ficha pase de `planned` a `completed` en un solo paso y que todos los cambios queden fuera de las superficies críticas.
- **Caché de verificación por huella de producto**: `adevv orquestar --verificar "<cmd>"` y la suite de cierre de versión reutilizan la evidencia en verde mientras no cambien ficheros fuera de `docs/plan/` y `docs/review/`.
- **Control de modelos, dificultad y cuotas**: `orchestration.json` configura arnés, modelo, esfuerzo, `niveles` (`sencilla`/`media`/`dificil`) y `reserva`, respetando `perfil` explícito en la ficha y registrando el consumo en `orquestar_metricas.jsonl` (`adevv metricas`, `adevv agentes`).
