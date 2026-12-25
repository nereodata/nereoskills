---
id: T-ADV-0059
title: "Conservar y verificar evidencias de revisión entre copias del proyecto"
type: tools
weight: 20
dificultad: dificil
version: ""
status: superseded
depende_de: []
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0059 · Conservar y verificar evidencias de revisión entre copias del proyecto

## Objetivo

Evitar que una integración pierda aprobaciones almacenadas en directorios ignorados. En Aprexx se localizaron seis informes aprobados en otra copia entre catorce ausentes en la principal.

## Criterios de aceptación

- [ ] **CA-M-1** Registrar ficha, alcance revisado, referencia, huella de las entradas relevantes, política, veredicto, fecha y procedencia. Conservar un índice verificable y una ubicación duradera para los informes sin incluir secretos ni rutas personales innecesarias.
- [ ] **CA-M-2** Permitir que una copia limpia recupere las evidencias o indique exactamente qué falta. Distinguir informe inexistente, inaccesible, alterado, rechazado, desactualizado y válido. Un fichero con la palabra aprobado no basta.
- [ ] **CA-M-3** Ofrecer recuperación explícita de informes históricos desde otra copia. Validar procedencia y alcance, invalidar cambios relevantes y evitar repetir revisiones por modificaciones demostrablemente ajenas.
- [ ] **CA-M-4** Probar traslado entre clones locales, informe ignorado por Git, manipulación del contenido, pérdida del almacén y cambio de código posterior. No declarar verde si falta evidencia exigible.

## Revisión personal de Iván

Pendiente antes de planificar. Elegir almacenamiento, retención y datos mínimos que se podrán compartir entre equipos.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
