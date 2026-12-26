## Adevv · desarrollo por ficha

Aplica estas instrucciones solo si la raíz del proyecto contiene `task_config.yaml`. Compruébalo también cuando empieces en una subcarpeta. Lee `PROJECT.md` si existe. Las consultas de solo lectura no requieren ficha.

Antes de actuar, lee y sigue el `SKILL.md` de Adevv correspondiente, aunque la petición esté en lenguaje natural. Si falta la skill o el comando necesario, detén la operación y explica qué falta.

- Para registrar una tarea usa `task-add` y para registrar un bug usa `bug-add`. Se permiten altas en `main`. El alta solo registra la ficha.
- Para implementar una tarea usa `task-dev` y para corregir un bug usa `bug-fix`. Si te piden registrar e implementar en la misma petición, termina el alta y aplica después la skill de desarrollo con el ID registrado.
- Antes de empezar o retomar cualquier desarrollo, incluidas las pruebas y la documentación, ejecuta `adevv comprobar <ID>` en la carpeta principal. En modo orquestado el motor hace esta comprobación. Solo trabaja en la rama de versión activa y con una ficha de esa versión.
- Si falta la ficha, estás en `main` o falla la comprobación, detén el desarrollo antes de editar. Conserva los cambios existentes y explica el motivo. Nunca eludas el bloqueo editando directamente, utilizando otra rama o cambiando la ficha.
- Para confirmar cambios usa `commit`. Una vez superadas las comprobaciones, haz el commit local sin pedir aprobación. En modo orquestado se encarga el motor.
- Para ejecutar `git push` necesitas autorización expresa del usuario para ese envío al remoto. Si ya la dio, no vuelvas a pedirla.
- Para abrir versión usa `start-version` y para cerrar o publicar usa `release`. Solicita aprobación humana explícita según `orquestar` antes de abrir, cerrar, publicar, reasignar una ficha o hacer una excepción. Una petición de desarrollo no autoriza excepciones. Nunca apruebes en nombre del usuario.
