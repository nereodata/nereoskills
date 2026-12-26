---
id: T-ADV-0070
title: "Actualizar la documentación de docs/orquestacion.md"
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

# T-ADV-0070 · Actualizar la documentación de docs/orquestacion.md

## Cambio que afecta al documento

El diagrama «Flujo del bucle» vuelve al selector sin pasar por Hades siempre que la superficie no sea crítica. Contradice las condiciones de exención descritas en la propia guía. Además, dirige el flujo a la revisión de versión cuando no hay fichas elegibles, incluso si queda una entrega individual pendiente de revisión o una ficha bloqueada.

## Resultado esperado

Mostrar en el diagrama que el selector atiende primero las entregas completadas sin dictamen válido ni exención registrada, también al reanudar el bucle. Volver a comprobar ese estado tras cada entrega. Si no hay trabajo elegible, distinguir la parada por bloqueos del paso a la revisión documental y de versión.

## Resolución y verificación · 2026-12-26

Artemisa corrigió el diagrama para mostrar la prioridad de las revisiones al reanudar el bucle y tras cada entrega. Distinguió la parada por bloqueos del cierre y mostró cómo las correcciones documentales vuelven al selector.

Comprobó los recorridos del diagrama y reprodujo la secuencia del selector en un proyecto temporal. Con `adevv orquestar --verificar` pasaron la suite aislada (241 pruebas y dos omisiones por requerir POSIX), la limpieza de instrucciones, el lint global y el formato de los tres documentos modificados.
