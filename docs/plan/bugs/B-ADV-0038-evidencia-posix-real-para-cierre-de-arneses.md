---
id: B-ADV-0038
title: "Obtener evidencia POSIX real para terminación de descendientes de arneses"
type: bug
weight: 1001
dificultad: sencilla
version: "v1.4.0"
status: completed
created_at: 2026-11-11
updated_at: 2026-12-18
origen: "B-ADV-0032; docs/review/test_reviews/B-ADV-0032-test-review.md; RT-02"
---

# B-ADV-0038: Evidencia POSIX real del cierre de arneses

## Descripción del fallo

Hades asignó RT-02 (BAJA, registrar) a humano porque el equipo era Windows sin
WSL instalado. La prueba de integración POSIX original se omitía en Windows
y la reescritura de 1.3 retiró la clase en `1b1d559`. Las pruebas deterministas no
acreditan por sí mismas la muerte real del descendiente ni el aislamiento.
Este registro no bloquea el dictamen APROBADO de las pruebas de B-ADV-0032.

## Reproducir y resolver

1. En un entorno POSIX con Python y el repositorio, ejecutar
   `python3 -B -m unittest -v tests.test_posix`.
2. Conservar evidencia de la prueba real sin skip: timeout y gracia tras JSON,
   grupo distinto del invocador y descendiente ausente o zombi.
3. Corregir cualquier fallo observado antes de declarar validación POSIX real.

## Evidencias

- Windows: 6 pruebas, 5 ejecutadas correctamente, 1 omitida por requerir POSIX.
- Informe de origen: RT-02, revisión independiente de Hades de B-ADV-0032.

## Resolución · 18 de diciembre de 2026

Se recuperó la cobertura sobre `perfiles.lanzar` mediante un arnés que crea un
hijo real con salida redirigida. El hijo informa de su PID, padre y grupo antes
del evento final. Ambas pruebas verifican un grupo propio distinto del invocador
y que el hijo desaparezca o quede zombi. El timeout devuelve 124 y el cierre
tras JSON devuelve 0 antes del límite total. No fue necesario cambiar el lanzador.

Ejecución local en Linux Alpine 6.12.122-0-virt i686, CPU emulada con v86
0.5.494, Python 3.12.16. Se cargaron los módulos de la rama y la prueba en
un sistema de archivos temporal sin acceso al perfil del usuario. En Windows
las dos pruebas requieren POSIX y se omiten explícitamente.

```text
test_gracia_tras_json_termina_el_grupo (tests.test_posix.SubprocesoColgadoTests.test_gracia_tras_json_termina_el_grupo) ... ok
test_timeout_termina_el_grupo (tests.test_posix.SubprocesoColgadoTests.test_timeout_termina_el_grupo) ... ok
Ran 2 tests in 4.265s
OK
```

SHA-256 de los bytes ejecutados, antes de normalizar finales de línea en Git.

- `tests/test_posix.py` — `f8c3155065c708cc30df1120dcbe6489068fb5488e6c740f5811792eb6d88662`
- `skills/orquestar/perfiles.py` — `f614a163571330d974f1b370e99fbfd04c2ae212bd694db0cc4bd3ae1558e03e`
