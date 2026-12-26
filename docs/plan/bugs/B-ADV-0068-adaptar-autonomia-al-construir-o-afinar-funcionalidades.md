---
id: B-ADV-0068
title: "Adaptar autonomía al construir o afinar funcionalidades"
type: bug
weight: 100
dificultad: media
version: "v1.5.1"
status: completed
created_at: 2026-12-26
depende_de: []
updated_at: 2026-12-26
---

# B-ADV-0068: Adaptar autonomía al construir o afinar funcionalidades

## Descripción del fallo
Los prompts conceden demasiada libertad cuando el objetivo es completar, corregir o afinar una funcionalidad existente. La distinción debe ser por funcionalidad, no por si la aplicación es nueva.

## Comportamiento esperado
- Al construir una funcionalidad nueva, explora soluciones con libertad dentro del objetivo y mantén la coherencia con el producto existente.
- Al completar, corregir o afinar una funcionalidad que ya funciona, parte de ella. Prioriza la intervención mínima suficiente. Conserva el comportamiento, la arquitectura y los flujos que no necesitan cambiar. En caso de duda, es preferible quedarse corto que introducir mejoras no solicitadas, sin omitir requisitos explícitos.
- Si ambos tipos de trabajo se combinan, aplica este criterio a cada parte. Resuelve autónomamente las decisiones técnicas; avisa si para cumplir el objetivo consideras necesario modificar un comportamiento existente o ampliar los requisitos.
- Hades debe valorar también los excesos de alcance, la proporcionalidad y si se ha alterado algo que debía conservarse, no solo los defectos.

Ejemplo ilustrativo: mejorar un tutorial existente implica guiar por los controles reales; una segunda ruta no solicitada no cumple aunque sus pruebas pasen. En una funcionalidad nueva sí cabe explorar alternativas dentro del objetivo.

## Alcance y validación
Ajustar únicamente las instrucciones pertinentes de Artemisa y Hades. No introducir clasificación rígida de tareas, nuevos controles, arquitectura ni burocracia. Verificar los prompts y las pruebas pertinentes.

## Resolución
Artemisa corrigió la pauta de autonomía uniforme y la omisión del alcance en la revisión de Hades. Cada funcionalidad se trata según lo que se pide crear o ajustar. Los cambios necesarios de comportamiento o requisitos se comunican con `--avisar`. Hades valora la proporcionalidad y lo que debía conservarse.

La comprobación de los prompts generados para `task-dev`, `bug-fix` y `review-code` falló antes y pasó después. Pasaron las seis pruebas de construcción, empaquetado y limpieza, el lint y el formato de los agentes. Ruff señaló diferencias de formato previas en `test_instructions_cleanliness.py` y `test_package_and_instructions.py`, sin cambios en esta ficha.
