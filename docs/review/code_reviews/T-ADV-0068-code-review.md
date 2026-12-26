**Veredicto:** RECHAZADO
Producto revisado: 9789c7d626592b4a57516024e642bcaf21b92d63535976f93b2e75b731daf47d
Fecha: 2026-12-26
Ficha: T-ADV-0068
Commit revisado: de5206491cb17f8e8c5d938de965c96e26d330b9

Revisé el diff frente a la ficha y a `PROJECT.md`. Las evidencias de Ruff, limpieza de instrucciones y suite completa corresponden a esta huella. Las pruebas cubren rechazo, corrección, aprobación, archivo del dictamen anterior, cambios administrativos y conflicto de ficha. Reproduje los casos siguientes en directorios temporales del proyecto con agentes y operaciones de Git simulados.

## Hallazgos

### 🟠 ALTA · Una aprobación de avance libera la entrega posterior (CA-M-1) · para: desarrollador

En `skills/orquestar/orquestar.py:1344-1358`, la invocación individual de Hades publica el dictamen aunque la ficha siga `in_progress`. Reproduje una aprobación en ese estado y después hice que Artemisa modificara `orchestration.json` y marcara la misma ficha como `completed`. El selector pasó a `revisar-version` y `pendientes_cierre()` devolvió `[]`. Hades nunca vio ese cambio crítico.

Conservar la revisión de avance sin que acredite la entrega aún pendiente. Probar que, al terminar esta secuencia, se selecciona `revisar-tarea` y el cierre sigue bloqueado. Una anotación posterior a una entrega ya aprobada debe seguir conservando su aprobación.

### 🟠 ALTA · Al retomar una ficha se exime todo el trabajo por los cambios del último paso (CA-M-1) · para: desarrollador

En `skills/orquestar/orquestar.py:1767-1789, 1831-1867`, la exención se decide con los archivos modificados durante la última invocación. Simulé una ficha `in_progress` con un cambio en `adevv/revisiones.py` ya confirmado y sin dictamen. Al retomar el trabajo desde un árbol limpio, Artemisa terminó el manual y cerró la ficha. El motor incluyó un informe `N/A` en la entrega, saltó a `revisar-version` y dejó el cierre sin pendientes.

Reservar la exención para entregas cuyo alcance completo conoce el motor. Si se retoma trabajo parcial sin esa certeza, dejar pendiente la revisión. Probar el caso junto a la exención válida de una entrega íntegramente documental, sin rastrear el historial.

### 🟡 MEDIA · La entrega puede cambiar las reglas de su propia exención · destino: registrar

En `skills/orquestar/orquestar.py:1778`, el motor consulta las rutas críticas después de las ediciones. Con la configuración inicial, tanto `orchestration.json` como `adevv/revisiones.py` eran críticos. Al cambiar `execution.critical_paths` a `["src/"]` en la misma entrega, `_exencion_revision()` emitió un `N/A` permanente para ambos archivos. Conviene evitar la exención automática cuando la entrega modifica la propia regla de revisión.
