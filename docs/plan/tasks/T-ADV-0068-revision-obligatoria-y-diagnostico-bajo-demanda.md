---
id: T-ADV-0068
title: "Revisión obligatoria y diagnóstico bajo demanda"
type: tools
weight: 120
dificultad: media
version: "v1.5.1"
status: planned
depende_de: []
origen: "Decisión de Iván del 25 de diciembre de 2026: reconstrucción simplificada desde 1.4.0"
created_at: 2026-12-25
updated_at: 2026-12-26
---

# T-ADV-0068 · Revisión obligatoria y diagnóstico bajo demanda

## Objetivo
Garantizar una revisión independiente de cada trabajo, conservar lo decidido y explicar incoherencias reales sin repetir auditorías de forma permanente.

## Criterios de aceptación
- [ ] **CA-M-1** Toda ficha que requiera revisión queda pendiente de ese paso si se invoca un agente por separado; no confundir implementación completada con revisión aprobada. Reutilizar el ciclo de revisión de 1.4.0. Conservar permanentemente los dictámenes con su fecha, ficha y referencia revisada; limpieza manual únicamente.
- [ ] **CA-M-2** Los dictámenes son memoria histórica que se consulta puntualmente para comprender decisiones. No implementar un mecanismo automático de obsolescencia ni volver a revisar dictámenes anteriores porque cambia una ficha, una anotación o una tarea nueva. El revisor del nuevo trabajo evalúa su impacto, alcance y regresiones; si descubre un defecto real se trata como tal. Mantener los chequeos deterministas de seguridad y calidad existentes.
- [ ] **CA-M-3** Ofrecer diagnóstico conciso de la incoherencia detectada y siguiente acción. Localizar y recuperar trabajo disperso o evidencias históricas solo a petición o ante un incidente real del proyecto, no como requisito rutinario. No ocultar ni borrar trabajo.
- [ ] **CA-M-4** Verificar ejecución ordinaria e individual, rechazo y aprobación, conservación de informe, actualización administrativa sin re-revisión y detección de una incoherencia real. Medir la suite y flujo habitual comparados con 1.4.0 sin introducir pruebas excesivas ni perder cobertura útil.
