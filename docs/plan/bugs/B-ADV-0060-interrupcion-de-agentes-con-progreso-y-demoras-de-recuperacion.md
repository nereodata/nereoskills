---
id: B-ADV-0060
title: "El orquestador interrumpe agentes con progreso y demora su recuperación"
type: bug
weight: 5
dificultad: media
version: "v1.3.13"
status: completed
created_at: 2026-12-16
updated_at: 2026-12-16
depende_de: []
---

# B-ADV-0060 · Supervisar el progreso y recuperar agentes sin esperas

## Fallo observado en Adevv 1.3.12

En Aprexx 1.9, Artemisa ejecutaba la tarea `T-APX-0348` con GPT-6.3 Astra MAX. El arnés devolvió `timeout: true` y código 124 a los 2.700 segundos pese a que continuaba desarrollando y verificando cambios.

El límite de B-ADV-0054 medía el tiempo total del proceso. El control de actividad se renovaba con cualquier salida y el bucle de B-ADV-0056 esperaba 60, 300 y 900 segundos al recuperar fallos técnicos. Al repetir un paso desde el selector, las ediciones parciales podían impedir iniciar la entrega. El lector de Telegram tenía su propio límite de 300 segundos.

## Corrección

El bucle, las revisiones y `--agente` comprueban el progreso cada 15 minutos. El supervisor compara estados del producto e informes y distingue las operaciones nuevas de las repeticiones. Conserva el cierre de descendientes y los límites explícitos. Telegram usa los eventos del lector para evitar atribuirle cambios realizados por otro proceso.

La recuperación ocurre dentro de la entrega original. Conserva el mandato, la sesión disponible y el perfil efectivo. El motor respeta las reservas permitidas, detiene las peticiones de intervención humana e informa si se repite el fallo sin avance. Los diagnósticos y decisiones quedan en las métricas. El plazo de las cuotas se gestiona por separado.

## Verificación

Las regresiones reprodujeron el límite y las esperas originales. La cobertura incluye una ejecución de más de una hora con reloj simulado, un subproceso real con salida repetitiva, recuperación con cambios parciales en Git, invocación dirigida, revisión de Hades, bloqueos humanos y conservación del modo de solo lectura de Telegram.

Pasaron las 204 pruebas de la suite completa en Windows, las comprobaciones de formato y lint de Ruff sobre los archivos modificados, la limpieza de instrucciones y `git diff --check`. El caso de Aprexx se reprodujo mediante pruebas aisladas, sin ejecutar el proyecto original.
