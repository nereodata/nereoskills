---
id: T-ADV-0054
title: "Exigir autorización humana verificable para excepciones al proceso"
type: tools
weight: 10
dificultad: dificil
version: ""
status: superseded
depende_de: [T-ADV-0048]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0054 · Exigir autorización humana verificable para excepciones al proceso

## Objetivo

Permitir una decisión excepcional de la persona responsable sin convertirla en un permiso general. El permiso de avanzar trabajo no implica poder cerrar, etiquetar, publicar ni desactivar revisiones.

## Criterios de aceptación

- [ ] **CA-M-1** Clasificar los controles que admiten excepción y los que siempre deben cumplirse. Mostrar la regla, motivo, riesgos, alternativas y alcance exacto antes de solicitar una decisión.
- [ ] **CA-M-2** Registrar identidad, canal verificable, proyecto, acción, ficha o lote, referencia de partida, duración y decisión. Una marca editable por el agente, un mensaje generado por este o el silencio no constituyen aprobación.
- [ ] **CA-M-3** Revalidar la autorización en el momento de uso, impedir su reutilización fuera de alcance y conservar el historial de concesión, consumo, revocación y caducidad. Ante un cambio material se necesita otra decisión.
- [ ] **CA-M-4** Probar aprobación válida, denegada, simulada por el agente, revocada, caducada y reutilizada desde otra copia. Documentar la frontera de confianza si agente y usuario comparten permisos locales.

## Revisión personal de Iván

Pendiente antes de planificar. Elegir el canal de aprobación fiable y las acciones que nunca admiten excepción.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
