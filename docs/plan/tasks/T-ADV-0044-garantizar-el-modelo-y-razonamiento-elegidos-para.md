---
id: T-ADV-0044
title: "Garantizar el modelo y razonamiento elegidos para cada tarea"
type: funcional
weight: 130
dificultad: dificil
version: "v1.3.10"
status: completed
depende_de: [T-ADV-0031]
created_at: 2026-12-16
updated_at: 2026-12-16
---

# T-ADV-0044 · Garantizar el modelo y razonamiento elegidos para cada tarea

## Objetivo de negocio

Si el responsable fija un modelo y esfuerzo para desarrollo o revisión de una tarea crítica, Adevv debe usar exactamente ese perfil o explicar por qué no puede continuar. No debe aparentar que una revisión usó el modelo pedido cuando ejecutó un sustituto.

## Caso de partida

En Adevv 1.3.9, la comprobación previa de Aprexx T-APX-0348 leyó `perfil.estricto: true` junto a los perfiles por rol, pero resolvió el modo estricto como desactivado y conservó candidatos de reserva tanto para Artemisa como para Hades. La ficha fija Astra 6.3 con esfuerzo máximo para desarrollo y Gemini 4 Neón con esfuerzo alto para revisión. No se llegó a invocar a los agentes. El comportamiento de referencia se define en T-ADV-0031.

## Criterios de aceptación

- [x] **CA-M-1** El mismo perfil de tarea fija arnés, modelo y esfuerzo efectivos tanto en el bucle como al lanzar un agente para esa ficha, incluidas las revisiones independientes. Verificar los argumentos que recibe cada arnés; el esfuerzo no se rebaja ni se ignora en silencio.
- [x] **CA-M-2** Con `perfil.estricto: true`, un problema de cuota, modelo o arnés no deriva a reservas ni a escaladas. La tarea queda en espera o bloqueada con una causa visible; no se registra una implementación ni un dictamen como realizados. Sin modo estricto, se conserva el comportamiento de reserva previsto y se informa de la sustitución.
- [x] **CA-M-3** Antes del arranque se puede comprobar el perfil resuelto por rol, incluido si se permite sustitución. El registro distingue el perfil pedido del que se ejecutó y permite identificar el motivo cuando ninguno arrancó.
- [x] **CA-M-4** Cubrir el caso de la 0348 con lanzadores simulados y reservas disponibles, tanto cuando los modelos elegidos funcionan como cuando fallan. Verificar que en modo estricto nunca se invoca a una reserva.

Fuera de alcance: cambiar las políticas de permisos de los lanzadores o implementar Aprexx 1.9.

## Verificación local

Se reprodujo la sustitución en los dos roles y se comprobó el arreglo con arneses simulados: éxito, fallo técnico, cuota agotada y arnés ausente. La consulta en solo lectura de T-APX-0348 confirma Astra 6.3 en `max` y Neón en `high`, sin reservas en ninguno. Pasaron 174 pruebas de la suite y la regresión ampliada, además de Ruff y la comprobación del diff. No se invocaron proveedores ni se actualizó la instalación activa.
