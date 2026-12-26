---
name: bug-fix
description: Diagnostica y corrige una anomalía conforme a la política del proyecto
---

# /bug-fix

Corrige la anomalía descrita en la ficha siguiendo `PROJECT.md` (si existe en la raíz del proyecto).

En uso interactivo, ejecuta `adevv comprobar <ID>` antes de empezar o retomar la ficha. En modo orquestado lo comprueba el motor. Si falla, comunica el motivo y detén la operación. Trabaja por turnos en la carpeta principal y la rama activa. Ante una petición de otra copia o rama por tarea, deja la excepción en espera hasta que el usuario decida cómo proceder.

1. **Aislar la causa raíz**: Lee la ficha, `PROJECT.md` y el código o contexto previo afectado. Cuando sea viable, reproduce o aísla primero el fallo para corregir la causa y no el síntoma.
2. **Corregir y verificar**: Aplica la solución más simple que resuelva el problema y verifícala según `PROJECT.md` (incluyendo comprobación automatizada que discrimine el fallo cuando proceda y regresiones del área tocada).
3. **Decidir o escalar**: Toma las decisiones técnicas necesarias; usa `adevv orquestar --preguntar <ID> "<pregunta>" --contexto "<contexto>"` solo ante bloqueos externos reales o dudas de negocio no deducibles.
4. **Cerrar**: Marca `status: completed` en la ficha con una nota breve de causa, solución y verificación. Actualiza documentación solo si quedó falsa. En modo orquestado deja las ediciones sin preparar y el motor hará el commit local. En uso interactivo haz commit semántico `fix` (`/commit`).
