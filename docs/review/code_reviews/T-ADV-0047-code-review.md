**Veredicto:** APROBADO
Producto revisado: 8c095856ac8f7eedeff07320b2aaa0e55672eee2076c645758c3a7442ff075c5

## Resumen de lo comprobado

- La apertura se detiene si la rama de una versión anterior contiene cambios pendientes, aunque su etiqueta anotada ya esté en `main`.
- La publicación ejecuta el preflight en la carpeta principal. Las pruebas cubren la restauración de la rama inicial ante un preflight fallido y la publicación satisfactoria en un repositorio remoto de prueba local.
