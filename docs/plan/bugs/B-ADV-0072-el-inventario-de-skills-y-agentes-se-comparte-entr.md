---
id: B-ADV-0072
title: "El inventario de skills y agentes se comparte entre perfiles del mismo arnés"
type: bug
weight: 1500
dificultad: media
version: ""
status: backlog
created_at: 2026-12-26
origen: "B-ADV-0071 (docs/review/code_reviews/B-ADV-0071-code-review.md, cbbb32f)"
depende_de: []
updated_at: 2026-12-26
---

# B-ADV-0072 · Aislar el inventario de skills y agentes de cada perfil

## Descripción del fallo

Con un mismo ADEVV_HOME y dos perfiles del mismo arnés, el registro de archivos utiliza el arnés y la ruta relativa. Al actualizar uno, las huellas ya no sirven para el otro. La sincronización marca conflictos en archivos intactos y puede dejar una skill con la política de aprobación de otra versión. Las reglas globales ya guardan la huella por ruta de perfil.

## Reproducción

1. Instalar 1.5.3 con dos directorios CODEX_HOME temporales y un ADEVV_HOME común.
2. Activar 1.5.2 en el primero y ejecutar `adevv instalar` en el segundo.
3. Comprobar los conflictos en la skill commit y los adaptadores de Clio, Cronos y Hades.

## Resultado esperado

Cada perfil debe actualizar sus archivos intactos sin conflictos espurios y conservar las ediciones personales. Verificar actualizaciones y vueltas atrás con ambos perfiles.

## Evidencia

Hades reprodujo también el problema en los adaptadores al pasar de 1.5.2 a 1.5.1. Véase `docs/review/code_reviews/B-ADV-0071-code-review.md` en cbbb32f.
