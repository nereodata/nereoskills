---
id: B-ADV-0058
title: "Evitar que la consulta de estado vuelva a recorrer el backlog por cada revisión"
type: bug
weight: 40
dificultad: sencilla
version: "v1.3.10"
status: planned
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
