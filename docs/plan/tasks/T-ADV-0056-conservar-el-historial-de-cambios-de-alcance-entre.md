---
id: T-ADV-0056
title: "Conservar el historial de cambios de alcance entre versiones"
type: tools
weight: 35
dificultad: media
version: ""
status: superseded
depende_de: []
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0056 · Conservar el historial de cambios de alcance entre versiones

## Objetivo

Permitir reconstruir qué se acordó, qué se entregó y qué se aplazó aunque el plan se reescriba o una rama desaparezca. Evitar que trasladar fichas convierta una entrega incompleta en un cierre aparente.

## Criterios de aceptación

- [ ] **CA-M-1** Conservar por entrega las fichas iniciales, altas, cambios de versión, absorciones, sustituciones, cancelaciones y pendientes. Vincular cada decisión a fecha, motivo, origen, destino, responsable y condición de revisión.
- [ ] **CA-M-2** Generar un resumen conciliado desde las fichas y el historial antes de abrir, traspasar o cerrar. Explicar diferencias con el plan, mantener bloqueos y dependencias y distinguir propuestas de versiones realmente abiertas.
- [ ] **CA-M-3** Detectar cambios directos de metadatos sin justificación y presentar una propuesta de conciliación. Permitir importar historia incompleta indicando qué se desconoce sin fabricar aprobaciones.
- [ ] **CA-M-4** Probar el paso de 14 a 47 fichas, 32 terminadas y 15 trasladadas. Verificar con una copia limpia que las 15 conservan su historia aunque vuelvan a moverse y que una edición posterior del plan no borra el rastro.

## Revisión personal de Iván

Pendiente antes de planificar. Precisar qué cambios de alcance se pueden registrar automáticamente y cuáles se reservan al responsable de producto.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
