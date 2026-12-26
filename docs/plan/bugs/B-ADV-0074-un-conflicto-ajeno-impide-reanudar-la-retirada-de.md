---
id: B-ADV-0074
title: "Un conflicto ajeno impide reanudar la retirada de una regla intacta"
type: bug
weight: 1500
dificultad: media
version: ""
status: backlog
created_at: 2026-12-26
origen: "revisar-version v1.5.3 (H-02) (docs/review/versions/v1.5.3-arquitectura.md)"
depende_de: []
updated_at: 2026-12-26
---

# B-ADV-0074 · Un conflicto ajeno impide reanudar la retirada de una regla intacta

## Descripción del fallo

El estado INCOMPLETO tiene prioridad sobre DESFASADO y el arranque solo reintenta los destinos desfasados. Tras aplazar una vuelta a 1.5.2 pueden quedar activas reglas y skills de 1.5.3.

## Reproducción

1. Con Codex como único destino, editar la copia local de skills/task-add/SKILL.md.
2. Simular un bucle activo al ejecutar `adevv actualizar 1.5.2`.
3. Finalizar el bucle y ejecutar `adevv --version` dos veces. Comprobar la regla y la skill commit.
4. Comparar con `adevv instalar` sin forzar, que sí aplica los cambios seguros.

## Resultado esperado

Reintentar automáticamente las acciones seguras y avisar del conflicto sin alterar el archivo personal.

## Evidencia

Hades registró el hallazgo H-02 en `docs/review/versions/v1.5.3-arquitectura.md`.
