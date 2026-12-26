**Veredicto:** RECHAZADO
Producto revisado: 66233e40a685068a0e079966be0c96ac304063a6c6704fed6a7640a2d7750bfa
Fecha: 2026-12-26T22:37:39.642340+01:00
Ficha: B-ADV-0071
Commit revisado: 97424afa8846d8eee9a2785e1fae2c40efeb6607

Revisé el diff de `97424af` frente a B-ADV-0071 y `PROJECT.md`. La regla distingue alta y desarrollo, exige validar la ficha al retomar el trabajo y reserva el envío al remoto a la autorización expresa. Las pruebas aportadas usan la CLI nueva incluso cuando simulan un registro anterior. Contrasté esa cobertura con las CLI de las etiquetas locales `v1.5.2` y `v0.1.0`, tres perfiles temporales y el árbol revisado como versión entrante. Simulé el catálogo de versiones y la presencia de bucles.

## Hallazgos

### 🟠 ALTA · La actualización desde v1.5.2 puede omitir la regla o perder su huella · para: desarrollador

En `adevv/updater.py:398-410` solo se carga el sincronizador entrante al activar la versión sin bucles. La resincronización posterior y `instalar` usan el módulo de la CLI instalada (`adevv/cli.py:134,193`). Reproduje ambos efectos con perfiles sincronizados inicialmente en v1.5.2.

- Con un bucle activo, ejecuté `adevv actualizar 1.5.3`. Tras simular su cierre, `adevv --version` anunció los tres destinos sincronizados y `adevv instalar` indicó «sin cambios». Faltaban `AGENTS.md`, `CLAUDE.md` y `GEMINI.md` en los tres perfiles.
- Sin bucle, `adevv instalar` creó los tres bloques durante la actualización automática. Al terminar la orden, la CLI anterior había reescrito los tres registros sin `reglas`. Al activar una versión de prueba con la plantilla modificada, los tres bloques intactos quedaron en conflicto porque faltaba la huella que comprueba `adevv/sync.py:255`.

La ruta de actualización debe conservar las huellas y completar la sincronización aplazada con un sincronizador compatible. Cubrir ambos recorridos desde la CLI anterior, comprobando los archivos y el registro al finalizar la orden completa.

### 🟠 ALTA · La instalación documentada deja al agente sin el comando obligatorio · para: desarrollador

Las órdenes de `README.md:14,17,120` instalan la CLI v0.1.0. Con esa CLI, `adevv instalar` activó la 1.5.3 y escribió las tres reglas, pero `adevv comprobar B-ADV-0071` terminó con código 2 e `invalid choice: 'comprobar'` antes de validar la ficha. Cambiar la versión activa del almacén deja el ejecutable de v0.1.0 en uso. Por tanto, `adevv/reglas_globales.md:5,9` obliga a detener incluso el desarrollo autorizado.

La instalación documentada debe dejar disponible una CLI que reconozca `adevv comprobar <ID>`. Verificarlo desde el punto de entrada que recibe el usuario tras instalar, además de inspeccionar el texto de la regla.
