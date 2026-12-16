**Veredicto:** APROBADO
Producto revisado: e8c93e1ef67e618611844aafadc46ee8bff58468df0d4d9ae8dc13a8a392d390

## T-ADV-0044 · Perfiles estrictos por rol

Revisé el cambio de `df55d72` y las correcciones posteriores. Con lanzadores simulados comprobé los argumentos de Codex para Astra 6.3 con esfuerzo `max` y de AGY para Neón con `high`. Ambos mantienen el perfil estricto ante un fallo técnico. También comprobé la disponibilidad de reservas en modo flexible.

Los tres hallazgos iniciales quedan resueltos. Un arnés incompatible con el esfuerzo se detiene antes del lanzamiento. La espera por cuota deja un único evento con el perfil solicitado y la causa. Hades solo registra un dictamen nuevo tras una ejecución correcta. Si escribe una aprobación parcial y falla, tanto el bucle como el lanzamiento manual recuperan el informe anterior o eliminan el parcial. Verifiqué además que el cierre sigue pendiente cuando falta el informe.

Pasaron las seis pruebas focalizadas, incluida la limpieza de distribuibles, y las comprobaciones de formato y lint de Ruff.
