---
id: T-ADV-0068
title: "Revisión obligatoria y diagnóstico bajo demanda"
type: tools
weight: 120
dificultad: media
version: "v1.5.1"
depende_de: []
origen: "Decisión de Iván del 25 de diciembre de 2026: reconstrucción simplificada desde 1.4.0"
created_at: 2026-12-25
updated_at: 2026-12-26
status: completed
---

# T-ADV-0068 · Revisión obligatoria y diagnóstico bajo demanda

## Objetivo
Garantizar una revisión independiente de cada trabajo, conservar lo decidido y explicar incoherencias reales sin repetir auditorías de forma permanente.

## Criterios de aceptación
- [x] **CA-M-1** Toda ficha que requiera revisión queda pendiente de ese paso si se invoca un agente por separado; no confundir implementación completada con revisión aprobada. Reutilizar el ciclo de revisión de 1.4.0. Conservar permanentemente los dictámenes con su fecha, ficha y referencia revisada; limpieza manual únicamente.
- [x] **CA-M-2** Los dictámenes son memoria histórica que se consulta puntualmente para comprender decisiones. No implementar un mecanismo automático de obsolescencia ni volver a revisar dictámenes anteriores porque cambia una ficha, una anotación o una tarea nueva. El revisor del nuevo trabajo evalúa su impacto, alcance y regresiones; si descubre un defecto real se trata como tal. Mantener los chequeos deterministas de seguridad y calidad existentes.
- [x] **CA-M-3** Ofrecer diagnóstico conciso de la incoherencia detectada y siguiente acción. Localizar y recuperar trabajo disperso o evidencias históricas solo a petición o ante un incidente real del proyecto, no como requisito rutinario. No ocultar ni borrar trabajo.
- [x] **CA-M-4** Verificar ejecución ordinaria e individual, rechazo y aprobación, conservación de informe, actualización administrativa sin re-revisión y detección de una incoherencia real. Medir la suite y flujo habitual comparados con 1.4.0 sin introducir pruebas excesivas ni perder cobertura útil.

## Resolución y verificación · 2026-12-26

Artemisa separó la implementación de la aprobación para que una invocación individual deje pendiente la revisión de Hades. El motor conserva cada ronda con su fecha, ficha y referencia. Registra las exenciones justificadas al entregar el cambio y evita reconstruirlas desde el historial. Solo otro fallo real de la suite abre una nueva ronda de reparación. Si un informe identifica otra ficha, el selector indica cómo comprobarlo y conserva los archivos.

Con `adevv orquestar --verificar` pasaron Ruff (formato y lint), la limpieza de instrucciones y la suite. Se comprobaron el flujo ordinario, la entrega individual, la autoaprobación descartada como dictamen, el rechazo, la corrección, la aprobación, el historial y un cambio administrativo sin nueva revisión. Los agentes y servicios externos se simularon.

En Windows y Python 3.12, dos ejecuciones consecutivas dieron 15,16 s para 214 pruebas en la etiqueta `v1.4.0` y 18,19 s para 240 en esta rama. Ambas omitieron dos casos exclusivos de POSIX. Los tiempos locales variaron entre ejecuciones (otra pasada de esta rama tardó 28,91 s). Sobre la misma copia, ambos selectores eligieron esta ficha antes de cerrarla. La mediana de 11 consultas a `estado()` tras calentamiento fue de 149,17 ms en 1.4.0 y 189,86 ms en esta rama.

## Correcciones tras la revisión · 2026-12-26

Artemisa corrigió los tres hallazgos. El motor archiva las revisiones de avance por separado y reserva la exención para entregas iniciadas en `planned` que mantienen las mismas rutas críticas. Las tres regresiones reprodujeron el salto a `revisar-version` y ahora comprueban que se selecciona `revisar-tarea` y se bloquea el cierre. Se mantienen la exención documental y la aprobación tras una anotación administrativa.

Con `adevv orquestar --verificar` pasaron 241 pruebas en 15,41 s, con otras dos omitidas por requerir POSIX. Pasaron también la limpieza de instrucciones, el lint global y el formato de los archivos modificados. El formato global señala 18 archivos ajenos a la tarea.
