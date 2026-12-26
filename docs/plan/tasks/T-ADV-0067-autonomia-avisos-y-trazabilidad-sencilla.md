---
id: T-ADV-0067
title: "Autonomía, avisos y trazabilidad sencilla"
type: tools
weight: 110
dificultad: media
version: "v1.5.1"
depende_de: []
origen: "Decisión de Iván del 25 de diciembre de 2026: reconstrucción simplificada desde 1.4.0"
created_at: 2026-12-25
updated_at: 2026-12-26
status: completed
---

# T-ADV-0067 · Autonomía, avisos y trazabilidad sencilla

## Objetivo
Mantener la autonomía técnica sin perder las decisiones de producto ni convertir cada cambio en una aprobación.

## Criterios de aceptación
- [x] **CA-M-1** Conservar en el propio registro de la ficha el cambio efectuado, su razón y responsable. No bloquear cambios operativos por comparar con un historial. No diseñar un sistema de fiscalización de metadatos ni revalidaciones por cambios administrativos.
- [x] **CA-M-2** Comunicar mediante un aviso sencillo las decisiones autónomas que el agente considera delicadas, dudosas o que cambian requisitos o incorporan algo no solicitado; explicar qué y por qué. Dentro del trabajo permitido el aviso no bloquea la ejecución. No convertir una mejora ajena al objetivo en trabajo automático.
- [x] **CA-M-3** Solo pedir una aprobación explícita para excepciones al proceso, como abrir/cerrar una versión, reasignar una ficha de versión o publicar. No crear un flujo de trabajo paralelo dentro de un proyecto: cada proyecto conserva su única carpeta y rama activa; si en el futuro hiciera falta coordinación entre módulos independientes, se diseñará aparte. Una decisión explícita del usuario en el chat de origen o Telegram es suficiente; comunicar la solicitud por ambos canales cuando estén disponibles, sin duplicar decisiones ni forzar Telegram. Mantener la acción excepcional en espera hasta recibir aprobación y distinguirla de los avisos informativos.
- [x] **CA-M-4** Verificar un cambio ordinario de ficha, un aviso sin bloqueo, una excepción denegada/no respondida y una aprobada. Aprovechar los mecanismos de intervención y notificación ya existentes de 1.4.0. No añadir una arquitectura general de gobierno.

## Resolución y verificación · 2026-12-26

Artemisa añadió a la ficha el cambio, motivo y responsable para conservar el contexto sin fiscalizar el historial. Separó los avisos informativos de las aprobaciones y reutilizó las preguntas del motor para que una decisión del chat de origen o Telegram baste. El bucle espera antes de abrir la rama y el cierre por Telegram respeta la misma decisión. Las instrucciones cubren la reasignación y las mejoras ajenas al objetivo.

Con `adevv orquestar --verificar` pasaron la suite completa (234 pruebas descubiertas en 14,73 s, 2 omitidas por requerir POSIX), el formato y lint de Ruff y la limpieza de instrucciones. Se probaron un cambio ordinario, el aviso de un agente aislado, la falta de respuesta, la denegación, la aprobación y la respuesta duplicada. Telegram y la publicación se simularon. Para aislar los repositorios de prueba, la suite descarta las variables de ficha y paso heredadas del motor.

## Correcciones tras la revisión de Hades · 2026-12-26

Artemisa corrigió los tres hallazgos del [dictamen](../../review/code_reviews/T-ADV-0067-code-review.md). Tras aprobar la vuelta de una ficha, una nueva ida requiere otro Q-ID. Si el registro es ilegible o inválido, el motor conserva el archivo y detiene la operación para evitar que una respuesta autorice otra solicitud. En Telegram, `/lanzar` muestra la misma previsión y el mismo Q-ID que `/estado`.

Las cuatro pruebas de regresión fallaron antes de la corrección y pasaron después. Con `adevv orquestar --verificar` pasaron la suite completa (238 pruebas descubiertas en 14,11 s, 2 omitidas por requerir POSIX), el formato y lint de Ruff y la limpieza de instrucciones. Las pruebas usaron repositorios temporales y Telegram simulado.
