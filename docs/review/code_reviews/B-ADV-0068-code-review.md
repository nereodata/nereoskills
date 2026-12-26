**Veredicto:** APROBADO
Producto revisado: 78eb59348add90120ee8410af00a8b424202606a173b9259458d6bd04b8ad677

Revisé el diff de `0569d00` frente a B-ADV-0068 y `PROJECT.md`. El cambio se limita a las instrucciones de Artemisa y Hades y al cierre de la ficha.

Artemisa aplica el criterio a cada funcionalidad, incluso en tareas mixtas. Puede explorar soluciones para lo nuevo y debe preservar lo que ya funciona en los ajustes, sin omitir requisitos explícitos. Mantiene la autonomía técnica y avisa mediante `--avisar` cuando el objetivo exige cambiar comportamientos o requisitos.

Hades debe valorar la proporcionalidad y el impacto de los excesos de alcance aunque las pruebas pasen. En el ejemplo de la ficha, esto permite señalar una segunda ruta de tutorial que se aparte de los controles reales.

Comprobé cómo se incorporan las instrucciones a `task-dev`, `bug-fix` y `review-code`. Las evidencias de construcción de prompts, empaquetado y limpieza están en verde para esta huella. Las diferencias de formato registradas en `test_instructions_cleanliness.py` y `test_package_and_instructions.py` son previas al cambio.
