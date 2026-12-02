---
id: B-ADV-0057
title: "Recuperar la corrección autónoma cuando falla la suite de cierre"
type: bug
weight: 10
dificultad: media
version: "v1.3.8"
status: completed
created_at: 2026-12-02
updated_at: 2026-12-02
---

# B-ADV-0057: Recuperar la corrección autónoma cuando falla la suite de cierre

## Descripción del fallo

La reescritura T-ADV-0042 (`1b1d559`) sustituyó la recuperación de B-ADV-0006 por una salida inmediata del bucle. Cuando la validación de cierre devuelve un código distinto de cero, `bucle()` avisa de que la suite está en rojo, pide registrar los fallos con `/bug-add` y termina con código 1.

## Reproducción

1. Dejar una rama `release/` o `hotfix/` sin trabajo elegible y con un fallo en el comando de `validation.command` o `--test`.
2. Ejecutar `adevv orquestar` hasta que compruebe la suite de cierre.
3. Observar la parada antes de la revisión o del cierre, sin ficha nueva en el backlog de la versión.

## Criterios de aceptación

- Al fallar el comando se registra un bug planificado en la versión activa, con el comando, el código de salida y la evidencia del fallo. El bucle ejecuta `bug-fix` y vuelve a comprobar la suite antes de revisar o cerrar.
- Si la suite sigue fallando tras una reparación, se reutiliza el bug de esa recuperación y se conserva el historial de intentos al relanzar el bucle. La recuperación escala la dificultad y tiene un límite explícito que deja el bug bloqueado con un aviso.
- La suite verde permite continuar el cierre y mantiene la reutilización de evidencia por huella del producto. Se comprueba el recorrido tanto en una rama `release/` como en una `hotfix/`.

## Evidencias

- Antecedente [B-ADV-0006](B-ADV-0006-suite-roja-al-cerrar-version-registra-bug-y-lo-arregla.md).
- Regresión introducida en [T-ADV-0042](../tasks/T-ADV-0042-reescribir-motor-minimo-y-aligerar-pruebas.md), commit `1b1d559`.

## Resolución

El bucle registra el último fallo con el comando, el código, la huella del producto y la cola de la salida. Ejecuta `bug-fix` a través del selector habitual y vuelve a comprobar la suite. Tras tres reparaciones fallidas en una dificultad, sube de nivel. Si agota los tres intentos en `dificil`, bloquea la ficha y avisa con el ID y la última salida.

Las reaperturas conservan las notas de las reparaciones anteriores. Si la reparación cambia la huella del producto, el motor pide un dictamen nuevo para el bug y para el cierre de la versión.

Las dos pruebas de regresión reprodujeron la parada en `v1.3.7` y pasan con el hotfix. La suite completa pasó en una copia limpia con 167 pruebas. También se verificaron Ruff, `git diff --check` y el registro en un repositorio Git temporal con cambios ajenos ya preparados.
