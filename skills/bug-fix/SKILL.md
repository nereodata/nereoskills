---
name: bug-fix
description: Diagnostica y corrige una anomalía conforme a la política del proyecto
---

# /bug-fix

Corrige la anomalía descrita en la ficha siguiendo `PROJECT.md` (si existe en la raíz del proyecto).

En uso interactivo, ejecuta `adevv comprobar <ID>` antes de empezar o retomar la ficha. En modo orquestado lo comprueba el motor. Si falla, comunica el motivo y detén la operación. Trabaja por turnos en la carpeta principal y la rama activa. Ante una petición de otra copia o rama por tarea, deja la excepción en espera hasta que el usuario decida cómo proceder.

1. **Aislar la causa raíz**: Lee la ficha, `PROJECT.md` y el código o contexto previo afectado. Cuando sea viable, reproduce o aísla primero el fallo para corregir la causa y no el síntoma.
2. **Corregir y verificar**: Aplica la solución más simple que resuelva el problema y verifícala según `PROJECT.md` (incluyendo comprobación automatizada que discrimine el fallo cuando proceda y regresiones del área tocada).
3. **Decidir y comunicar**. Resuelve los detalles técnicos. Si una decisión dentro del objetivo es delicada, dudosa, cambia requisitos o incorpora algo no pedido, explícala en el chat y usa `adevv orquestar --avisar <ID> "<cambio>" "<motivo>"`. Continúa sin esperar. Propón aparte las mejoras ajenas al objetivo. Para excepciones como reasignar una ficha, abrir o cerrar versión o publicar, aplica la aprobación de /orquestar. Usa `adevv orquestar --preguntar <ID> "<pregunta>"` ante un bloqueo externo real.
4. **Cerrar**. Registra en la ficha qué cambió, por qué, quién lo hizo y cómo lo verificó. Conserva las notas anteriores y marca `status: completed`. Actualiza la documentación de uso si quedó desfasada. En modo orquestado deja las ediciones sin preparar y el motor hará el commit local. En uso interactivo haz commit semántico (`/commit`).
5. **Revisión independiente**. `completed` registra la implementación. Deja los dictámenes a Hades. Si trabajas por separado, indica la revisión pendiente y cómo retomarla con `adevv orquestar` tras confirmar la entrega local.
