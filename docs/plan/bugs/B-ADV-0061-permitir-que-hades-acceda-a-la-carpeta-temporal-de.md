---
id: B-ADV-0061
title: "Permitir que Hades acceda a la carpeta temporal de revisión en Windows"
type: bug
weight: 5
dificultad: media
version: "v1.4.0"
status: planned
created_at: 2026-12-18
updated_at: 2026-12-18
origen: "Cierre de v1.4 en release/v1.4 tras T-ADV-0046"
depende_de: []
---

# B-ADV-0061 · Permitir que Hades acceda a la carpeta temporal de revisión en Windows

## Fallo y reproducción

En la carpeta principal sobre 73125bc, iniciar la revisión documental con Hades bajo el aislamiento de Codex en Windows. El agente puede leer los dos manuales, pero recibe acceso denegado al leer cambios.patch. El motor rechaza correctamente la falta de documentacion.json y no permite publicar.

Python 3.12.10 crea TemporaryDirectory con permisos privados. En la misma carpeta de revisión, icacls muestra seis entradas heredadas en el directorio padre, cero en el temporal privado y seis en un directorio creado normalmente. El segundo uso de temporales para renovar dictámenes de Hades comparte este problema.

## Aceptación

- [ ] El directorio de intercambio de cada invocación hereda los permisos del proyecto en Windows, conserva la privacidad en POSIX y se limpia al salir también ante un error.
- [ ] Mantener el aislamiento del arnés y todas las verificaciones de autoría, referencia, huella y contenido. Un informe ausente sigue bloqueando el cierre.
- [ ] Añadir una regresión y repetir el recorrido documental con el arnés de revisión real antes de publicar.
