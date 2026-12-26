---
id: B-ADV-0073
title: "Dos instalaciones simultáneas pueden perder la huella de un perfil"
type: bug
weight: 1500
dificultad: media
version: ""
status: backlog
created_at: 2026-12-26
origen: "revisar-version v1.5.3 (H-01) (docs/review/versions/v1.5.3-arquitectura.md)"
depende_de: []
updated_at: 2026-12-26
---

# B-ADV-0073 · Dos instalaciones simultáneas pueden perder la huella de un perfil

## Descripción del fallo

Dos sincronizaciones que comparten ADEVV_HOME pueden leer el mismo registro y sustituirlo cada una por su copia. Ambas informan de éxito aunque solo se conserve una huella.

## Reproducción

1. Configurar dos perfiles CODEX_HOME temporales con el mismo ADEVV_HOME.
2. Entre la planificación del primero y la escritura de su registro, sincronizar el segundo.
3. Retirar la plantilla y verificar el conflicto que aparece en AGENTS.md del segundo perfil pese a que su bloque está intacto.

## Resultado esperado

Conservar ambas huellas ante escrituras simultáneas y retirar las reglas intactas sin conflicto.

## Evidencia

Hades registró el hallazgo H-01 en `docs/review/versions/v1.5.3-arquitectura.md`.
