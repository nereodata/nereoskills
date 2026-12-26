---
id: T-ADV-0073
title: "Actualizar la documentación de README.md"
type: funcional
dificultad: sencilla
version: "v1.5.3"
status: planned
origen: revisión documental v1.5.3
huella_revision_documental: df27b820e8c2d22f0c0e839c12f06b3a32a77157996d75045101a3fe0b8765a8
weight: 100
depende_de: []
created_at: 2026-12-26
updated_at: 2026-12-26
---

# T-ADV-0073 · Actualizar la documentación de README.md

## Cambio que afecta al documento

El README afirma que la primera orden sin bucles reintenta la sincronización. Al volver a 1.5.2, un conflicto en otra skill puede impedir ese reintento y dejar activas la regla y la skill commit de 1.5.3 (B-ADV-0074). Con varios perfiles del mismo arnés que comparten ADEVV_HOME, incluso tras ejecutar adevv instalar en cada uno puede quedar la skill commit de 1.5.3 en conflicto aunque se haya retirado la regla global (B-ADV-0072). En ambos casos el agente puede seguir haciendo commits sin pedir la aprobación prevista en 1.5.2.

## Resultado esperado

Matizar el reintento automático y explicar cómo comprobar la vuelta a 1.5.2. Una vez detenidos los bucles, consultar adevv --version por perfil y, si hay conflictos o copias pendientes, ejecutar adevv instalar sin --forzar para aplicar los cambios seguros. Revisar los conflictos restantes y verificar que se retiró el bloque global y que skills/commit/SKILL.md vuelve a pedir aprobación antes de reanudar los chats.
