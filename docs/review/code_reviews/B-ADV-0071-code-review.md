**Veredicto:** APROBADO
Producto revisado: 2474d749f38be450ddb31bae8d45713e589157408e24ecda2072d9acd8d468f9
Fecha: 2026-12-26T22:55:23.814809+01:00
Ficha: B-ADV-0071
Commit revisado: f146b117c23118c50ef1afa92e07a31e7e895eb2

Revisé el diff desde `f8a010e` frente a la ficha, `PROJECT.md` y los dos hallazgos de la ronda anterior. No existe un informe de replanteamiento. Se mantienen las conclusiones previas sobre la migración de la CLI y las reglas de alta, desarrollo y autorización.

**Ambos hallazgos quedan resueltos.** Con la CLI candidata, los árboles de `HEAD` y `v1.5.2`, perfiles temporales y el catálogo y los procesos simulados, comprobé que `adevv actualizar 1.5.2` retiró los bloques intactos en los tres arneses, conservó el texto personal y restauró la skill `commit` con aprobación. Los tres destinos quedaron sincronizados. Al alternar dos perfiles de Codex con el mismo `ADEVV_HOME`, cada uno retiró su bloque sin conflictos en `AGENTS.md`. Las huellas de las reglas se guardan por ruta normalizada.

Las pruebas añadidas cubren la vuelta aplazada, los bloques editados incluso con `--forzar`, el cambio de archivo preferente en Codex, la migración de huellas por nombre y la actualización independiente de la plantilla en dos perfiles.

## Hallazgos

### 🟡 MEDIA · El inventario de skills y agentes sigue compartido entre perfiles · destino: registrar

Al volver a 1.5.2 desde el primer perfil y ejecutar `adevv instalar` en el segundo, la CLI avisó de cuatro conflictos en archivos intactos. El segundo perfil conservó la skill `commit` de 1.5.3 y los adaptadores de Clio, Cronos y Hades. Aunque se retiró la regla global, esa copia de la skill aún indica hacer el commit sin pedir aprobación.

El inventario general se identifica solo por arnés y ruta relativa (`adevv/sync.py:369,419,605`). Al sincronizar el primer perfil se sustituyen las huellas que necesita el segundo. Reproduje el mismo problema en los tres adaptadores al pasar de 1.5.2 a 1.5.1 con los sincronizadores de esas etiquetas. Es un defecto previo del inventario general que la CLI comunica como conflicto. Corresponde tratarlo por separado de la sincronización de reglas de esta ficha.
