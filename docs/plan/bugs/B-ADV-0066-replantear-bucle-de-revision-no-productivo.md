---
id: B-ADV-0066
title: "Replantear un bucle de revisión no productivo"
type: bug
weight: 1
dificultad: dificil
version: "v1.5.0"
status: completed
depende_de: []
created_at: 2026-12-26
updated_at: 2026-12-26
origen: "Decisión de Iván tras los 20 rechazos de la 0066; recuperar el análisis independiente de atasco"
---

# B-ADV-0066 · Replantear un bucle de revisión no productivo

Tras varios rechazos de una misma ficha (tres por defecto), un agente independiente con modelo frontera y razonamiento alto analiza el objetivo, los hallazgos, las correcciones y las pruebas. Decide si el trabajo ya es suficientemente bueno, si conviene seguir con una corrección concreta, o si necesita al usuario. Si lo acepta, cierra la ficha, conserva el dictamen y explica la decisión con un aviso; jamás da por verdes pruebas fallidas. Si requiere intervención, para y avisa por el chat de ejecución y Telegram cuando esté disponible. No generar otra cadena ilimitada de revisiones. Reutilizar mecanismos del motor y probar los tres resultados con casos representativos.

## Entrega verificada
Al tercer rechazo por defecto, evaluador independiente configurable (Astra high / reserva Neón high). Conserva dictamen de Hades, solo admite APROBAR si existe evidencia pertinente de la ficha y huella vigente sin rojo; CONTINUAR concede una corrección concreta, luego cierra o bloquea. Los avisos finales usan salida de ejecución y Telegram existente.

Pruebas representativas del orquestador mediante arneses simulados (sin consumir proveedores): suite global `python -m tests.suite`: OK · 221/221 en 11,56 s, 2 omitidas POSIX. Ruff sobre Python modificado: OK. La prueba con proveedores reales se realizará en el desarrollo de 1.5.1.
