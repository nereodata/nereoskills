---
id: B-ADV-0061
title: "Permitir que Hades acceda a la carpeta temporal de revisión en Windows"
type: bug
weight: 5
dificultad: media
version: "v1.4.0"
status: completed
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

- [x] El directorio de intercambio de cada invocación hereda los permisos del proyecto en Windows, conserva la privacidad en POSIX y se limpia al salir también ante un error.
- [x] Mantener el aislamiento del arnés y todas las verificaciones de autoría, referencia, huella y contenido. Un informe ausente sigue bloqueando el cierre.
- [x] Añadir una regresión y repetir el recorrido documental con el arnés de revisión real antes de publicar.

## Corrección y verificación

Se usa un directorio exclusivo por invocación con el modo predeterminado
en Windows y 0700 en POSIX. No se modifican los permisos de directorios
existentes. El motor conserva las validaciones del parche y del dictamen.
La regresión con la creación anterior falló en Windows al observar el modo
0700. Tras el cambio comprueba el modo de creación, dos invocaciones
aisladas y la limpieza tras una excepción. Pasaron la regresión, limpieza,
formato de los dos módulos y lint. La primera batería con el caso nuevo
pasó con 214 casos en 18,25 s, incluidas dos omisiones POSIX. La comprobación
con el arnés real se acredita en la revisión documental obligatoria de 1.4.

La repetición con Hades y el arnés de reserva Codex leyó el parche y los
dos documentos candidatos. El motor validó y registró el [dictamen sin
correcciones](../../review/versions/v1.4-documentacion.json) en `e599f39`.
La verificación de cierre pasó con 214 casos en 14,19 s según el ejecutor
y dos omisiones POSIX. Hades aprobó la revisión transversal en `0528d09`.
