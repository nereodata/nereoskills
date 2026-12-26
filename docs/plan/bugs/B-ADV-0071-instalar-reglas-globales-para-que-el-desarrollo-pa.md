---
id: B-ADV-0071
title: "Instalar reglas globales para que el desarrollo pase por las skills de Adevv"
type: bug
weight: 20
dificultad: dificil
version: "v1.5.3"
created_at: 2026-12-26
updated_at: 2026-12-26
depende_de: []
status: completed
---

# B-ADV-0071 · Aplicar las reglas de Adevv al iniciar un chat directo

## Fallo observado

En v1.5.2, la instalación sincroniza las skills, los agentes y los flujos de trabajo. Una conversación directa puede pasar del alta de una ficha a editar en main sin haber leído bug-fix o task-dev ni haber ejecutado la comprobación de rama, versión y ficha.

## Reproducción y evidencias

1. Instalar en perfiles temporales vacíos de Codex, Claude Code y Antigravity.
2. Inspeccionar las instrucciones globales y el registro de sincronización.
3. Comprobar que existen las skills de desarrollo pero falta la regla que debe activar su uso. Se observó en la gestión de B-ADV-0070.

## Criterios de aceptación

- [x] Al instalar y actualizar, sincronizar una regla común para los tres arneses sin modificar cada repositorio. Activarla solo en proyectos con task_config.yaml.
- [x] Diferenciar alta y desarrollo. Exigir la skill correspondiente y adevv comprobar <ID> antes de editar o retomar trabajo, también ante peticiones combinadas. Ante un bloqueo, detenerse y pedir autorización expresa para cualquier excepción.
- [x] Preservar instrucciones personales, evitar duplicados, detectar conflictos y respetar los destinos desactivados.
- [x] Probar con perfiles temporales y documentar el alcance de las instrucciones frente a los permisos efectivos del agente.

## Resolución · 2026-12-26

Codex incorporó la regla común de desarrollo por ficha en la instalación y las actualizaciones. El sincronizador conserva el contenido personal fuera del bloque y registra solo la huella de las instrucciones de Adevv. La regla guía a los agentes en proyectos con `task_config.yaml`. El sistema operativo sigue gestionando los permisos efectivos.

Por indicación de Iván, los commits locales validados se hacen sin pedir aprobación. La skill `commit` y la regla global exigen autorización expresa para enviar cambios al remoto. Se mantienen los controles de apertura, cierre y publicación.

## Verificación

Las pruebas reprodujeron la ausencia del bloque global en v1.5.2. Con la corrección pasaron 263 pruebas y se omitieron 2 exclusivas de POSIX. Pasaron Ruff y la limpieza de instrucciones. Se probó la actualización, la conservación de preferencias y conflictos, y la doble instalación del paquete v1.5.3 con tres perfiles temporales y sin cambios en el proyecto consumidor. No se modificaron los perfiles personales ni se publicó la versión.

**Adevv** · estado `in_progress`.

Hades rechazó la entrega. Ver docs/review/code_reviews/B-ADV-0071-code-review.md.

## Corrección tras la revisión · 2026-12-26

Codex separó las huellas en los registros `sync/reglas-<arnés>.json` para que una CLI anterior que reescribe el inventario de archivos no las pierda. El README usa el paquete 1.5.3 y explica la actualización del ejecutable con pip o uv. Una CLI ya instalada de una versión anterior no adquiere comandos nuevos al cambiar el puntero del motor. Por eso la migración requiere actualizar también el ejecutable y completar la sincronización con él.

Se reprodujo la pérdida de huellas y se añadió cobertura de la reanudación con registros antiguos. En entornos temporales se instalaron los paquetes construidos desde v1.5.2 y desde la candidata 1.5.3. Se probó la activación de la candidata por la CLI anterior, inmediata y aplazada, con catálogo y detección de bucles simulados. Al completar la migración con el ejecutable nuevo se verificaron los tres archivos y sus huellas, la actualización de la plantilla y `adevv comprobar B-DEM-0001` en la rama del proyecto de prueba. Pasaron 265 pruebas, con 2 omitidas por requerir POSIX, y las comprobaciones de Ruff.

**Adevv** · estado `in_progress`.

Hades rechazó la entrega. Ver docs/review/code_reviews/B-ADV-0071-code-review.md.

## Segunda corrección tras la revisión · 2026-12-26

Artemisa (Codex) reprodujo los dos hallazgos de Hades. La CLI 1.5.3 usa su propio sincronizador al activar una versión sin plantilla porque el de 1.5.2 dejaba vigente la orden de confirmar sin aprobación. Al activar o reanudar, comprueba la huella antes de retirar cada bloque, conserva los bytes externos y señala los conflictos incluso con `--forzar`. En Codex revisa también el archivo alternativo por si cambió la preferencia. Las huellas se guardan por ruta normalizada para que dos perfiles del mismo arnés puedan actualizarse por separado. Se mantiene la lectura de las huellas anteriores por nombre.

Con la etiqueta local `v1.5.2` (`f5e1950261`), perfiles temporales, catálogo y detección de procesos simulados, se verificaron la vuelta inmediata, la aplazada y la vuelta con ediciones personales en los tres bloques. Se comprobó el contenido de cada archivo, la aprobación en la skill `commit`, la reinstalación y el estado de cada destino en `adevv --version`.

Pasaron 28 pruebas focalizadas y la comprobación de limpieza de instrucciones. La suite completa `python -m tests.suite` registró 270 correctas y 2 omitidas por requerir POSIX. Ruff pasó el lint de los tres módulos y el formato de `sync.py`, las pruebas y el tramo modificado de `updater.py`.
