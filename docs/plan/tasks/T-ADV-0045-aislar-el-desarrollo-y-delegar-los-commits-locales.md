---
id: T-ADV-0045
title: "Aislar el desarrollo y delegar los commits locales en Adevv"
type: tools
weight: 140
dificultad: dificil
version: "v1.3.11"
status: completed
depende_de: [T-ADV-0044]
created_at: 2026-12-16
updated_at: 2026-12-16
---

# T-ADV-0045 · Aislar el desarrollo y delegar los commits locales en Adevv

## Objetivo

Desarrollar y revisar sin conceder al agente permisos generales sobre el equipo. El motor gestiona Git localmente y conserva el trabajo si no puede confirmar el paso de forma segura.

## Criterios de aceptación

- [x] **CA-M-1** Desarrollo, revisión, invocación manual y reservas usan permisos restringidos al proyecto, sin opciones de ejecución sin restricciones. Un arnés sin modo compatible se rechaza con diagnóstico y sin rebajar la política.
- [x] **CA-M-2** El agente edita y verifica en el proyecto. El motor valida y confirma localmente el trabajo de la ficha en la rama prevista, sin pedir al agente credenciales, acceso de escritura a Git ni publicación.
- [x] **CA-M-3** Un fallo de lanzamiento, validación o Git, cambios previos, cambio de rama o rutas inseguras no generan un commit automático del trabajo ni un cierre falso. Se conservan las ediciones y se explica el bloqueo.
- [x] **CA-M-4** Cubrir con lanzadores simulados y repositorios temporales el recorrido correcto, las reservas y los fallos. Documentar el límite de permisos y la recuperación.

## Resolución y verificación

El motor entrega instrucciones y perfiles restringidos a los agentes. Valida la rama, la ficha, las rutas y el índice antes de confirmar una instantánea privada en Git. Una revisión sin confirmar queda pendiente. La [guía de orquestación](../../orquestacion.md#permisos-y-commits-del-bucle) explica las opciones por arnés y la recuperación.

En Windows pasaron las 193 pruebas, incluidas las 16 de entrega y permisos. Ruff verificó el formato y el lint del cambio. Se comprobó el contenido del wheel y la distribución fuente en un directorio temporal. La [revisión independiente](../../review/code_reviews/T-ADV-0045-code-review.md) quedó aprobada. Las pruebas usaron lanzadores simulados y repositorios Git locales, sin sesiones de proveedores.
