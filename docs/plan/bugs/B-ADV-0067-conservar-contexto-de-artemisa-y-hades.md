---
id: B-ADV-0067
title: "Conservar el contexto de Artemisa y Hades durante una ficha"
type: bug
weight: 2
dificultad: media
version: "v1.5.0"
status: planned
depende_de: []
created_at: 2026-12-26
updated_at: 2026-12-26
origen: "Recuperar continuidad de T-ADV-0008, perdida en la reescritura del motor 1.3"
---

# B-ADV-0067 · Conservar el contexto de los agentes

Durante el ciclo de una misma ficha, Artemisa y Hades conservan sus propios hilos independientes en las sucesivas correcciones y revisiones. Reutilizar la reanudación existente sin reinyectar innecesariamente instrucciones y contexto, mantener separados roles y fichas, y avisar cuando por un fallo técnico o cambio necesario de modelo no sea posible mantener el hilo. Verificar la continuidad real de los identificadores de sesión y el aislamiento entre roles/fichas, sin ampliar el sistema de ejecución.
