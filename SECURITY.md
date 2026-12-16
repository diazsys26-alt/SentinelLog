# Política de seguridad

## Alcance

SentinelLog está diseñado para ejecutarse **de forma local y para un solo usuario**. El servidor HTTP escucha únicamente en `127.0.0.1`, sin autenticación propia, y no debe exponerse a Internet ni a redes no confiables.

## Reportar una vulnerabilidad

Si encuentras un problema de seguridad (por ejemplo, ejecución de código mediante un log manipulado, inyección en los reportes exportados, evasión del token CSRF o del permiso de exportación), **no abras un issue público**.

Usa en su lugar el reporte privado de GitHub: pestaña **Security → Report a vulnerability** de este repositorio.

Incluye, si es posible:

- Pasos para reproducir el problema y la versión o *commit* afectado.
- Un archivo de log o CSV mínimo que lo demuestre (con datos sintéticos).
- El impacto que consideras que tiene.

## Versiones con soporte

Solo la rama `main` recibe correcciones.
