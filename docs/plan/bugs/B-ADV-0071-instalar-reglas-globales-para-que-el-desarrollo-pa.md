---
id: B-ADV-0071
title: "Instalar reglas globales para que el desarrollo pase por las skills de Adevv"
type: bug
weight: 20
dificultad: dificil
version: "v1.5.3"
status: planned
created_at: 2026-12-26
updated_at: 2026-12-26
depende_de: []
---

# B-ADV-0071 · Aplicar las reglas de Adevv al iniciar un chat directo

## Fallo observado

En v1.5.2, la instalación sincroniza las skills, los agentes y los flujos de trabajo. Una conversación directa puede pasar del alta de una ficha a editar en main sin haber leído bug-fix o task-dev ni haber ejecutado la comprobación de rama, versión y ficha.

## Reproducción y evidencias

1. Instalar en perfiles temporales vacíos de Codex, Claude Code y Antigravity.
2. Inspeccionar las instrucciones globales y el registro de sincronización.
3. Comprobar que existen las skills de desarrollo pero falta la regla que debe activar su uso. Se observó en la gestión de B-ADV-0070.

## Criterios de aceptación

- [ ] Al instalar y actualizar, sincronizar una regla común para los tres arneses sin modificar cada repositorio. Activarla solo en proyectos con task_config.yaml.
- [ ] Diferenciar alta y desarrollo. Exigir la skill correspondiente y adevv comprobar <ID> antes de editar o retomar trabajo, también ante peticiones combinadas. Ante un bloqueo, detenerse y pedir autorización expresa para cualquier excepción.
- [ ] Preservar instrucciones personales, evitar duplicados, detectar conflictos y respetar los destinos desactivados.
- [ ] Probar con perfiles temporales y documentar el alcance de las instrucciones frente a los permisos efectivos del agente.
