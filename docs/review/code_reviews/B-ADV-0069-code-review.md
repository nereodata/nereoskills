**Veredicto:** APROBADO
Producto revisado: 8d3efd50a7a25dd985ba904a5211c7b2268b2df5cc34b759eacb0a408bf3cee7
Fecha: 2026-12-26T16:09:29.519944+01:00
Ficha: B-ADV-0069
Commit revisado: e0fb41edcc6cd9ebd17194ef2f55b726662bb5e6

Ficha: B-ADV-0069

Commit revisado: `e0fb41e`

La pregunta, la respuesta y la recuperación tras un fallo escriben sobre la misma ficha. Así se conservan el propietario y los permisos. La cabecera se valida antes de escribir. Se mantienen el BOM, la protección de fichas cerradas, el paso de `blocked` a `planned` al responder y el guardado atómico del JSON bajo bloqueo.

Las regresiones de `tests/test_entrega.py` comprueban la identidad del archivo y la recuperación de los bytes originales. Cubren la escritura parcial, la validación fallida y los errores del registro, con reintento sin duplicar anotaciones. La ficha documenta la comprobación en Windows del propietario, los permisos y el acceso de la cuenta original.

Persiste el riesgo aceptado de que una interrupción abrupta deje la ficha incompleta durante la escritura directa.
