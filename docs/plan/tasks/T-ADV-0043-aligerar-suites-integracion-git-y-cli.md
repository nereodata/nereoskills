---
id: T-ADV-0043
title: "Aligerar las suites heredadas de integración Git y CLI para bajar la batería total a ~10-15s"
type: infra
weight: 90
dificultad: media
version: "v1.4.0"
status: in_progress
depende_de: []
created_at: 2026-11-14
updated_at: 2026-12-18
---

# T-ADV-0043: Aligerar las suites heredadas de integración Git y CLI para bajar la batería total a ~10-15s

## 🎯 Objetivo de Negocio
Tras reducir el motor en `T-ADV-0042` (`test_orquestar.py` en `1.0s`, batería total de `501s` a `~45s`), los `~39s` restantes provienen de 5 suites heredadas (`test_updater.py`, `test_revision_release.py`, `test_install_and_release.py`, `test_cli_commands.py` y `test_conversacion_telegram_lectura.py`) que crean ~200 subprocesos `git.exe`/`python.exe`/`.cmd` reales en Windows y copian repositorios completos para validar variantes de mensajes o ramas de lógica pura. Sustituir esa repetición pesada por pruebas unitarias en memoria dejando solo 1-2 pruebas de humo reales por subsistema reducirá la batería completa a `~10-15s` en Windows sin perder cobertura real.

## 📋 Criterios de Aceptación (Nivel Máster)
- [x] **CA-M-1 (Integración acotada a humo real):** `test_updater.py`, `test_revision_release.py`, `test_install_and_release.py`, `test_cli_commands.py` y `test_conversacion_telegram_lectura.py` conservan 1-2 pruebas reales de integración (`git archive`/`push`/`--fondo`/wrapper CLI) por capacidad crítica y trasladan las permutaciones de mensajes, errores y tablas de decisión a pruebas unitarias sin subprocesos redundantes.
- [x] **CA-M-2 (Cero llamadas accidentales a WMI/red en tests):** Ninguna prueba invoca `Get-CimInstance Win32_Process` ni `git ls-remote` remoto salvo las pruebas unitarias específicas de `test_processes.py` (simuladas).
- [ ] **CA-M-3 (Tiempo objetivo en Windows):** La ejecución completa `python -m unittest discover -s tests` pasa al 100% en verde en `<= 15s` en Windows manteniendo `ruff check` limpio.

## Medición del 18 de diciembre de 2026

Se midieron 152,197 s en Windows antes del cambio. La instrumentación de
subprocesos detectó 11 consultas WMI, 46 llamadas a ls-remote y una prueba de
escalada de 25,78 s que repetía la integración Git en seis reparaciones.

Las pruebas de mensajes y decisiones usan ahora datos locales. Se conserva
la ejecución real de archivo, publicación, alta concurrente, arranque en
segundo plano y cierre tras un fallo. La prueba de escalada mantiene las seis
rondas y el reinicio del bucle. Otra prueba comprueba la recuperación completa
con Git. Las pruebas que requieren el mismo historial parten de una plantilla
temporal aislada y conservan sus propios índices, ramas y archivos.

Un control de subprocesos durante la suite no detectó llamadas WMI ni
consultas Git externas. Quedaron 13 consultas ls-remote de integración local.
Ruff check pasa. La ejecución secuencial con el Git nativo de Windows tardó
76,474 s. De 213 casos, 211 pasaron en Windows y los dos exclusivos de POSIX
se verificaron en Linux según B-ADV-0038. El objetivo de 15 s sigue abierto.

## Ensayo de la batería completa en paralelo

`python -m tests.suite` descubre los mismos casos que `unittest discover -s tests`
y reparte sus identificadores entre un máximo de diez procesos. Verifica los
identificadores al distribuirlos y al cargarlos, comprueba los recuentos e
informa de las omisiones. Los módulos nuevos entran automáticamente. Se
limita el transporte de Git a archivos locales en el proceso de pruebas.

En este Windows con 16 procesadores lógicos, tres ejecuciones consecutivas
cronometradas desde PowerShell, incluido el arranque de Python, tardaron
13,12 s, 13,11 s y 13,42 s. En cada una se descubrieron los 213 casos,
pasaron 211 y se omitieron los dos de POSIX. Se verificó aparte que una
aserción fallida, un error de importación y una colección vacía producen
salida distinta de cero.

El ensayo conserva las integraciones con Git de revisión documental,
recuperación de una suite fallida y registro de deuda tras un rechazo. Esas
tres pruebas tardaron juntas 20,3 s en la medición secuencial. El tiempo
paralelo se registra por separado del criterio secuencial original.

En una repetición del comando secuencial se midieron 75,656 s. Se añadió
una aserción explícita para comprobar que las seis reparaciones y el reinicio
solo solicitan un identificador de bug. Pasaron la prueba focalizada, la de
limpieza y una nueva ejecución completa en paralelo en 14,98 s incluyendo
el arranque. El margen depende de la carga del equipo.
