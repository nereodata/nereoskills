---
id: T-ADV-0045
title: "Aislar el desarrollo y delegar los commits locales en Adevv"
type: tools
weight: 140
dificultad: dificil
version: "v1.3.11"
status: planned
depende_de: [T-ADV-0044]
created_at: 2026-12-16
updated_at: 2026-12-16
---

# T-ADV-0045 · Aislar el desarrollo y delegar los commits locales en Adevv

## Objetivo

Desarrollar y revisar sin conceder al agente permisos generales sobre el equipo. El motor gestiona Git localmente y conserva el trabajo si no puede confirmar el paso de forma segura.

## Criterios de aceptación

- [ ] **CA-M-1** Desarrollo, revisión, invocación manual y reservas usan permisos restringidos al proyecto, sin opciones de ejecución sin restricciones. Un arnés sin modo compatible se rechaza con diagnóstico y sin rebajar la política.
- [ ] **CA-M-2** El agente edita y verifica en el proyecto. El motor valida y confirma localmente el trabajo de la ficha en la rama prevista, sin pedir al agente credenciales, acceso de escritura a Git ni publicación.
- [ ] **CA-M-3** Un fallo de lanzamiento, validación o Git, cambios previos, cambio de rama o rutas inseguras no generan un commit automático del trabajo ni un cierre falso. Se conservan las ediciones y se explica el bloqueo.
- [ ] **CA-M-4** Cubrir con lanzadores simulados y repositorios temporales el recorrido correcto, las reservas y los fallos. Documentar el límite de permisos y la recuperación.
