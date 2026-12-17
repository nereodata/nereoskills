---
id: T-ADV-0046
title: "Revisar el impacto documental antes de publicar una versión"
type: tools
weight: 100
dificultad: media
version: "v1.4.0"
status: completed
depende_de: []
created_at: 2026-12-17
updated_at: 2026-12-17
---

# T-ADV-0046 · Revisar el impacto documental antes de publicar una versión

## Objetivo

Mantener los manuales, tutoriales y guías de uso al día con cada versión. Si la revisión previa detecta documentación desactualizada, detener la publicación y encargar las correcciones al bucle antes de retomar el cierre.

## Criterios de aceptación

- [x] **CA-M-1** Al iniciar el cierre de una release o un hotfix, revisar el impacto documental antes de integrar, etiquetar o publicar. Comparar la versión candidata con la publicación de referencia e identificar los manuales, tutoriales y guías que explican el comportamiento afectado, incluidos los documentos ausentes del diff.
- [x] **CA-M-2** Registrar el alcance revisado y el motivo de cada corrección necesaria. Si la documentación sigue vigente, conservar el resultado de la revisión y continuar el cierre.
- [x] **CA-M-3** Si hay correcciones, suspender la publicación y registrar cada corrección abordable como tarea `planned` de la misma versión. La ficha identifica el documento, el comportamiento que cambió y el resultado esperado. Reintentar el cierre reutiliza las tareas ya registradas para los mismos hallazgos.
- [x] **CA-M-4** El orquestador ejecuta y verifica esas tareas mediante su flujo habitual, y retoma el cierre evaluando la documentación sobre la versión corregida. Los pendientes y una revisión incompleta bloquean la publicación también cuando se invoca el cierre directamente. Si cambia el contenido relevante de la versión candidata, se revisa su nuevo impacto antes de publicar.
- [x] **CA-M-5** Verificar los recorridos con documentación vigente, con un tutorial desactualizado que estaba fuera del diff, con reanudación sin duplicar tareas y con bloqueo de publicación mientras queden correcciones pendientes.

## Resolución y verificación

El bucle compara el candidato con la versión anterior etiquetada y conserva un dictamen ligado a la huella del producto. Asigna las correcciones a la misma versión y reutiliza una ficha por documento. La publicación directa bloquea los dictámenes ausentes, desactualizados o con correcciones pendientes.

Pasaron 211 pruebas en la suite y las cinco regresiones del módulo de revisión documental con los últimos ajustes. La [revisión independiente](../../review/code_reviews/T-ADV-0046-code-review.md) quedó aprobada.
