---
id: B-ADV-0068
title: "Adaptar autonomÃ­a al construir o afinar funcionalidades"
type: bug
weight: 100
dificultad: media
version: "v1.5.1"
status: planned
created_at: 2026-12-26
depende_de: []
updated_at: 2026-12-26
---

# B-ADV-0068: Adaptar autonomÃ­a al construir o afinar funcionalidades

## DescripciÃ³n del fallo
Los prompts conceden demasiada libertad cuando el objetivo es completar, corregir o afinar una funcionalidad existente. La distinciÃ³n debe ser por funcionalidad, no por si la aplicaciÃ³n es nueva.

## Comportamiento esperado
- Al construir una funcionalidad nueva, explora soluciones con libertad dentro del objetivo y mantÃ©n la coherencia con el producto existente.
- Al completar, corregir o afinar una funcionalidad que ya funciona, parte de ella. Prioriza la intervenciÃ³n mÃ­nima suficiente. Conserva el comportamiento, la arquitectura y los flujos que no necesitan cambiar. En caso de duda, es preferible quedarse corto que introducir mejoras no solicitadas, sin omitir requisitos explÃ­citos.
- Si ambos tipos de trabajo se combinan, aplica este criterio a cada parte. Resuelve autÃ³nomamente las decisiones tÃ©cnicas; avisa si para cumplir el objetivo consideras necesario modificar un comportamiento existente o ampliar los requisitos.
- Hades debe valorar tambiÃ©n los excesos de alcance, la proporcionalidad y si se ha alterado algo que debÃ­a conservarse, no solo los defectos.

Ejemplo ilustrativo: mejorar un tutorial existente implica guiar por los controles reales; una segunda ruta no solicitada no cumple aunque sus pruebas pasen. En una funcionalidad nueva sÃ­ cabe explorar alternativas dentro del objetivo.

## Alcance y validaciÃ³n
Ajustar Ãºnicamente las instrucciones pertinentes de Artemisa y Hades. No introducir clasificaciÃ³n rÃ­gida de tareas, nuevos controles, arquitectura ni burocracia. Verificar los prompts y las pruebas pertinentes.
