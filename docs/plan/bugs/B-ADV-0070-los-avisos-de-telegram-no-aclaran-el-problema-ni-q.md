---
id: B-ADV-0070
title: "Los avisos de Telegram no aclaran el problema ni qué se espera del destinatario"
type: bug
weight: 110
dificultad: dificil
version: ""
status: backlog
created_at: 2026-12-26
updated_at: 2026-12-26
depende_de: []
---

# B-ADV-0070 · Los avisos de Telegram no aclaran el problema ni qué se espera del destinatario

## Descripción del fallo
El motor reenvía diagnósticos internos con el nombre de la carpeta. El vigilante y las confirmaciones del buzón componen sus propios mensajes. Cuesta distinguir qué ha ocurrido, a qué afecta y si hay que responder. Todos los proyectos deben recibir avisos breves, legibles en el móvil, redactados por el modelo con el contexto del evento y la acción real cuando proceda.

## Reproducción
1. Simular credenciales, transporte y un evento de bloqueo con una aprobación pendiente.
2. Comparar el texto enviado con el de un aviso informativo y con el de una caída del bucle.
3. Comprobar que se reenvían cadenas internas, sin una redacción común que explique la situación.

## Evidencias
Revisados avisar y notificar_altas en skills/orquestar/orquestar.py y vigilar_caida_bucle en skills/telegram_gateway/gateway.py. Las órdenes interactivas y las decisiones deben conservar su comportamiento.
