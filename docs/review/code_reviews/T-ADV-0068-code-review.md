**Veredicto:** APROBADO
Producto revisado: c689e8aaef8c4c699cf068adb61fb206f896531e79b8c6adfca9cda15fde8202
Fecha: 2026-12-26
Ficha: T-ADV-0068
Commit revisado: a8dd091c8689b36fe2eeb75aa7c8d564695ce1f2

Revisé esta ronda frente a T-ADV-0068, `PROJECT.md` y el dictamen anterior. Los tres hallazgos quedan resueltos. No hay informe de replanteamiento.

- **Revisión de avance.** Si la ficha no está completada al iniciar o terminar la revisión, el motor archiva el avance por separado. Comprobé además con un informe escrito en disco que se conserva byte a byte el rechazo anterior y que, al completar la ficha, el selector exige `revisar-tarea` y el cierre sigue bloqueado.
- **Trabajo retomado.** La exención requiere que la ficha pase de `planned` a `completed` en el mismo paso. La regresión cubre el cambio crítico ya confirmado seguido de una entrega documental. Se conserva la exención para una entrega íntegramente documental.
- **Rutas críticas.** El motor compara las reglas iniciales con las finales antes de conceder la exención. La prueba que modifica las reglas junto con código crítico comprueba tanto la selección de `revisar-tarea` como el bloqueo del cierre.

Las correcciones conservan las aprobaciones tras anotaciones administrativas y evitan recorrer el historial en el flujo ordinario. Las evidencias de la suite, el lint global, la limpieza de instrucciones y el formato de los archivos modificados están en verde para esta huella. Comprobé que los 18 archivos que señala el formato global quedan fuera del diff de la tarea.
