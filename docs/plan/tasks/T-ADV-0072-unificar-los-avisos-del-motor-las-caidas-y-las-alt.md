---
id: T-ADV-0072
title: "Unificar los avisos del motor, las caídas y las altas privadas de Telegram"
type: funcional
weight: 110
dificultad: dificil
version: ""
status: backlog
created_at: 2026-12-26
updated_at: 2026-12-26
origen: B-ADV-0070
depende_de: []
---

# T-ADV-0072 · Unificar los avisos del motor, las caídas y las altas privadas de Telegram

## Objetivo
Recibir avisos coherentes en todos los proyectos sin perder filtros, destinatarios ni garantías de entrega.

## Criterios de aceptación
- [ ] Usar el redactor común en avisos del motor, caídas del bucle y confirmaciones diferidas sin modificar la conversación ni las respuestas interactivas.
- [ ] Respetar filtros y entrega privada, conservar el PID si falla la entrega de la alerta y evitar llamadas al modelo sin destinatarios.
- [ ] Documentar y probar el flujo de extremo a extremo con servicios simulados.
