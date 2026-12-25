---
id: T-ADV-0066
title: "Control ágil de carpeta, versión y cierre"
type: tools
weight: 100
dificultad: media
version: "v1.5.0"
status: planned
depende_de: []
origen: "Decisión de Iván del 25 de diciembre de 2026: reconstrucción simplificada desde 1.4.0"
created_at: 2026-12-25
updated_at: 2026-12-25
---

# T-ADV-0066 · Control ágil de carpeta, versión y cierre

## Objetivo
Garantizar que Adevv trabaja en la carpeta principal y en la rama y versión correctas, sin saltarse fichas pendientes ni ocultarlas. Autonomía ordinaria sin burocracia.

## Criterios de aceptación
- [ ] **CA-M-1** Antes de iniciar o retomar un trabajo, comprobar carpeta principal, rama activa, versión declarada y ficha asignada a esa versión. Solo se permite otra carpeta/rama de su versión con autorización expresa. Una discrepancia detiene esa operación y se explica de forma breve.
- [ ] **CA-M-2** Detectar fichas ocultas o ausentes del inventario y fichas pendientes de versiones anteriores. No eliminar, cambiar de versión ni esconderlas para continuar. Antes de abrir/cerrar, impedir que queden pendientes sin decisión explícita de producto. Las fichas futuras permanecen en espera.
- [ ] **CA-M-3** Usar las mismas comprobaciones ligeras desde el orquestador, las órdenes individuales y la integración/CI de cambios realizados fuera de Adevv en lo que sea verificable. No construir otra infraestructura de auditoría ni recorrer el historial completo en cada paso.
- [ ] **CA-M-4** Reproducir casos representativos del incidente Aprexx: carpeta o rama incorrecta, ficha de otra versión, inventario parcial y cierre con pendientes, más el caso ordinario correcto. Comparar el coste con la base 1.4.0 en condiciones equivalentes; preservar la agilidad de las operaciones habituales.
