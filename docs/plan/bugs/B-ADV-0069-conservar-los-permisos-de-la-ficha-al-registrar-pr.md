---
id: B-ADV-0069
title: "Conservar los permisos de la ficha al registrar preguntas y respuestas"
type: bug
weight: 20
dificultad: media
version: "v1.5.2"
status: completed
created_at: 2026-12-26
updated_at: 2026-12-26
origen: "Kubumi, T-AFN-0520, pregunta Q-0008 del 26 de diciembre de 2026"
depende_de: []
---

# B-ADV-0069 · Conservar los permisos de la ficha al registrar preguntas y respuestas

## Fallo observado

En Kubumi, al registrar Q-0008 desde el sandbox de Codex, el orquestador perdió acceso a la ficha T-AFN-0520 y se detuvo con `PermissionError`. En Windows, `_guardar_con_ficha` en `skills/orquestar/intervencion.py` sustituye el archivo por una copia creada en un directorio temporal privado. La copia conserva los permisos restrictivos del temporal. El mismo riesgo existe al responder y al restaurar la copia de respaldo.

## Reproducción

1. En un proyecto de prueba en Windows, comprobar con `icacls` los permisos heredados de una ficha abierta y anotar su propietario.
2. Desde otra cuenta con acceso al proyecto, ejecutar `adevv orquestar --preguntar <ID> "¿Continuar?"`. Comprobar el acceso desde la cuenta original.
3. Repetir la comprobación tras `adevv orquestar --responder <Q-ID> "Sí"` desde la cuenta que registró la pregunta.

Con Python 3.12.10 se reprodujo el cambio en un archivo de prueba. Tras copiarlo al directorio privado y sustituir el original desaparecieron las entradas de acceso heredadas del proyecto.

## Simplificación propuesta

La ficha es local y normalmente tiene un único escritor. Conservar sus bytes originales en memoria, preparar y validar el cambio en memoria y escribir sobre el mismo archivo. Si falla el guardado del registro, restaurar el contenido original en la propia ficha. Mantener el bloqueo y la escritura atómica del JSON existentes. Evitar copias temporales de la ficha, ajustes manuales de permisos y nuevos mecanismos de concurrencia.

Se acepta que una interrupción abrupta durante la escritura directa pueda dejar una ficha incompleta.

## Criterios de aceptación

- [x] Al preguntar y responder se conservan el propietario y los permisos de la ficha. Verificar en Windows que la cuenta original mantiene el acceso.
- [x] La pregunta bloquea la ficha y la respuesta la devuelve a `planned`. Se mantienen la trazabilidad en la ficha y el registro, el BOM si existe y la protección de fichas cerradas.
- [x] Si falla la validación o el guardado del registro, se conservan los contenidos anteriores y se puede reintentar sin duplicar anotaciones.
- [x] Añadir una regresión que detecte la sustitución del archivo y comprobar los casos de error y reintento en `tests/test_entrega.py`.

## Implementación y verificación · 26 de diciembre de 2026

Codex eliminó las copias temporales y la sustitución de la ficha en `intervencion.py`. La cabecera se valida en memoria y la escritura conserva el archivo original. Si la escritura o el registro fallan, se restauran los bytes anteriores en el mismo archivo cuando su contenido ha cambiado. El registro JSON mantiene su bloqueo y guardado atómico.

Las dos regresiones nuevas fallaron con el código anterior porque cambiaba la identidad del archivo al preguntar y al recuperarse de un error. Con la corrección pasan ambas y el reintento tras una escritura parcial, una validación fallida o un error del registro. En una ficha de prueba de Windows se comprobó con `Get-Acl` que el propietario y el descriptor de seguridad se mantenían tras preguntar, revertir y responder. La cuenta original pudo abrir la ficha para lectura y escritura en los tres pasos.

`python -m tests.suite` terminó con 257 pruebas correctas y dos omitidas por requerir POSIX. Ruff y la comprobación de limpieza de instrucciones pasaron.
