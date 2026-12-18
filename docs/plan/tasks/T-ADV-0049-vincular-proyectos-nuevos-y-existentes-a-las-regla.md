---
id: T-ADV-0049
title: "Vincular proyectos nuevos y existentes a las reglas de Adevv"
type: tools
weight: 60
dificultad: media
version: ""
status: backlog
depende_de: [T-ADV-0048]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0049 · Vincular proyectos nuevos y existentes a las reglas de Adevv

## Objetivo

Conseguir que una sesión directa de Codex, Claude Code o Antigravity encuentre las reglas del proyecto antes de elegir una skill. La instalación global actual no garantiza esa lectura.

## Criterios de aceptación

- [ ] **CA-M-1** Ofrecer un flujo para iniciar proyectos y otro para vincular repositorios existentes, por ejemplo `adevv iniciar` y `adevv vincular`. Distinguir instalación por usuario y vinculación versionada por proyecto.
- [ ] **CA-M-2** Mostrar previamente los cambios. Incluir instrucciones identificables en los archivos compatibles de cada arnés, como AGENTS.md, CLAUDE.md o GEMINI.md. Conservar contenido propio, restricciones locales y configuración previa. No fijar una versión de producto en instrucciones permanentes.
- [ ] **CA-M-3** Detectar bloques ausentes, duplicados, alterados u obsoletos al migrar o diagnosticar. Comparar versión de las reglas, motor activo y copias sincronizadas. No sobrescribir ediciones locales en silencio.
- [ ] **CA-M-4** Probar en repositorios temporales una segunda vinculación sin diferencias, actualización, desvinculación selectiva, conflicto con instrucciones existentes y clon limpio sin Adevv instalado. No tocar perfiles de usuario reales.

## Revisión personal de Iván

Pendiente antes de planificar. Elegir los archivos que se gestionarán por defecto y qué hacer cuando la versión instalada sea anterior a la requerida.
