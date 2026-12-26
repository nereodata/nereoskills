**Veredicto:** RECHAZADO
Producto revisado: b17eb8c5cfe4702abb2e1ed02e9c9a3a54bf1208d9cb003c37bcc4362688e8dd
Fecha: 2026-12-26T22:46:41.462506+01:00
Ficha: B-ADV-0071
Commit revisado: f8a010e23d4922bee982b76b0346c1eea87c0f2f

Revisé el diff desde `6340f0a` frente a la ficha y `PROJECT.md`. La regla limita su aplicación a proyectos con `task_config.yaml`, separa alta y desarrollo y exige comprobar la ficha al retomar el trabajo. La corrección de `4dceaf7` resuelve los dos hallazgos previos en la ruta documentada de migración. Las huellas sobreviven a la reescritura del inventario antiguo y el README exige actualizar también el ejecutable y completar la instalación sin bucles.

## Hallazgos

### 🟠 ALTA · Volver a 1.5.2 deja instrucciones contradictorias sobre la aprobación del commit · para: desarrollador

Con la CLI candidata, los árboles de `HEAD` y `v1.5.2` y tres perfiles temporales ejecuté `adevv instalar`, `adevv actualizar 1.5.2`, `adevv instalar` y `adevv --version`. Simulé el catálogo y la ausencia de bucles. Las cuatro órdenes terminaron con código 0. La segunda instalación indicó «sin cambios» y los tres destinos figuraban como sincronizados con 1.5.2.

En los tres perfiles, la skill `commit` de 1.5.2 volvió a exigir aprobación, pero `AGENTS.md`, `CLAUDE.md` y `GEMINI.md` conservaron la orden de hacer el commit sin pedirla (`adevv/reglas_globales.md:11`). El agente puede así omitir la aprobación que exige la versión elegida. El sincronizador entrante de 1.5.2 desconoce el bloque (`adevv/updater.py:398-410`) y la CLI nueva lo ignora cuando la versión activa carece de plantilla (`adevv/sync.py:346-354`).

Al volver a una versión sin plantilla, retirar solo el bloque gestionado cuya huella coincida, conservar las instrucciones personales y señalar los conflictos si se editó el bloque. Cubrir la vuelta a 1.5.2 y comprobar el contenido y el estado de los tres destinos.

### 🟡 MEDIA · Dos perfiles del mismo arnés comparten la huella de la regla · destino: registrar

Con un mismo `ADEVV_HOME` instalé la misma plantilla en dos directorios `CODEX_HOME` distintos. Tras cambiar la plantilla de prueba, el primer perfil se actualizó y el segundo quedó `INCOMPLETO` por conflicto en `AGENTS.md`, aunque su bloque seguía intacto. El registro usa solo el arnés y el nombre del archivo (`adevv/sync.py:343-351,561-563`). Al sobrescribir la huella del primer perfil, se pierde la referencia que necesita el segundo. Conviene distinguir las rutas de los perfiles al consultar y guardar las huellas.
