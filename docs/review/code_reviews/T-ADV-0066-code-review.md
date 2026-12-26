**Veredicto:** APROBADO
Producto revisado: fc2d05688958ed04347c43c65b2e9a03c09b2bad3ef4ff37afbaa3010b94a697

Revisé el cambio `be8054b` frente a T-ADV-0066, `PROJECT.md` y los tres hallazgos anteriores. Los tres quedan resueltos.

- **Inventario (CA-M-2).** Se contrastan las carpetas con las de HEAD incluso al volver a las rutas predeterminadas. La regresión cubre una tarea bloqueada que quedaría oculta aunque siga visible un bug cancelado, tanto antes como después de preparar el cambio de configuración.
- **Respuestas (CA-M-1 y CA-M-3).** Al responder por pregunta o por ficha, el motor valida la pertenencia antes de guardar la respuesta. Si la versión difiere, conserva la pregunta, la ficha y el índice. En el caso válido, solo confirma la ficha reactivada.
- **Reintentos (CA-M-1 y CA-M-3).** Si cambia la versión declarada tras agotar el tiempo, `resolver-version` se detiene antes de la segunda invocación y conserva las ediciones. La apertura desde `main` mantiene su validación propia.

**Verificación y coste (CA-M-4).** Comprobé que la evidencia en verde de Ruff, limpieza de instrucciones y suite completa corresponde a la huella actual. La ficha registra 229 pruebas descubiertas, 2 omitidas por requerir POSIX y 14,08 s de ejecución. La mediana local de `estado()` subió de 130,64 ms en 1.4.0 a 183,88 ms. Considero proporcionados los 53,24 ms adicionales por consulta para detectar cambios de rutas con una lectura local de `HEAD:task_config.yaml`.
