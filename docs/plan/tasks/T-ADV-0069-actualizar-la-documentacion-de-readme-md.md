---
id: T-ADV-0069
title: "Actualizar la documentación de README.md"
type: funcional
dificultad: sencilla
version: "v1.5.1"
status: completed
origen: revisión documental v1.5.1
huella_revision_documental: c689e8aaef8c4c699cf068adb61fb206f896531e79b8c6adfca9cda15fde8202
weight: 100
depende_de: []
created_at: 2026-12-26
updated_at: 2026-12-26
---

# T-ADV-0069 · Actualizar la documentación de README.md

## Cambio que afecta al documento

La tabla de revisiones, el flujo de desarrollo y el resumen de calidad vinculan la revisión de ficha a las superficies críticas o a un rechazo previo. El flujo sitúa además «completed» y el commit después de Hades. En v1.5.1 una entrega individual o un trabajo retomado pueden requerir revisión aunque el último cambio solo afecte a un manual.

## Resultado esperado

Alinear los tres apartados con el orden real del bucle. Artemisa marca la implementación como «completed» y el motor confirma la entrega local. Si falta un dictamen válido o una exención N/A registrada por el motor, queda pendiente «revisar-tarea» y se bloquea el cierre. Indicar cómo reanudar la revisión tras confirmar una entrega individual y enlazar las condiciones de exención de la guía.

## Resolución y verificación · 2026-12-26

Artemisa corrigió la tabla, el flujo y el resumen de calidad del README para distinguir la implementación, el commit local y la revisión. Documentó cómo reanudar una entrega individual y comprobó los enlaces a la guía.

Con `adevv orquestar --verificar` pasaron la suite aislada (241 pruebas y dos omisiones por requerir POSIX), la limpieza de instrucciones, el lint global y el formato de los tres archivos modificados. El formato global señala 18 archivos ajenos a la tarea.
