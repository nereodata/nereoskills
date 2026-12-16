---
id: B-ADV-0058
title: "Evitar que la consulta de estado vuelva a recorrer el backlog por cada revisión"
type: bug
weight: 40
dificultad: sencilla
version: "v1.3.10"
status: completed
created_at: 2026-12-09
depende_de: []
updated_at: 2026-12-09
---

# B-ADV-0058. Evitar que la consulta de estado vuelva a recorrer el backlog por cada revisión

En Kubumi, `adevv orquestar --estado` tarda entre 8 y 12 segundos en leer el estado de una versión con unas 550 fichas. El perfil midió 6.313 lecturas de cabecera. La consulta vuelve a buscar cada ficha completada a pesar de que el backlog ya contiene su ruta. Durante el diagnóstico automatizado, un temporizador de volcado de trazas se activó dentro de esa consulta y Python 3.12 mostró un fallo de acceso a memoria en Windows.

## Criterios de aceptación

- La consulta entrega las fichas ya descubiertas al selector de revisiones y conserva el orden y las reglas de selección.
- Una prueba de regresión comprueba que las fichas se leen una vez durante el recorrido, incluidas las cuyo nombre difiere de su identificador.
- Se verifica el comando sobre el backlog de Kubumi, sin temporizadores internos de volcado ni servicios externos.

## Resolución y verificación

El selector reutiliza la ruta de cada ficha y los directorios maestros del recorrido inicial. La regresión incluye una ficha histórica cuyo nombre de archivo difiere del identificador y verifica el siguiente paso de revisión. Falló con siete lecturas antes del arreglo y pasó con tres, una por ficha. El comando de Kubumi conservó su resultado en tres ejecuciones de 3,00 a 3,33 s.

El aviso de las 19:30 coincidió con una consulta ejecutada por el revisor del temario con `faulthandler.dump_traceback_later(5, exit=True)`. La instrucción del aviso cae en el código de volcado de trazas de `python312.dll`. Los diez avisos del día hasta las 22:45 usaron tres instrucciones del mismo recorrido de trazas. Windows conservó el texto del aviso y los registros de revisión acreditan diagnósticos repetidos, aunque algunos avisos carecen de un registro individual del comando. La guía de orquestación indica cómo esperar la consulta con el seguimiento del arnés.

Pasaron 42 pruebas de orquestación, revisión y limpieza del contenido distribuible, además de Ruff y `git diff --check`.
