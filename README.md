# SentinelLog

Programa en Python para revisar registros de inicio de sesión y detectar ataques: fuerza bruta, rociado de contraseñas y cuentas comprometidas. Guarda los incidentes en SQLite y tiene un panel web local.

## Cómo usarlo

Descarga o clona el repositorio y abre una terminal en la carpeta.

Se necesita Python 3.9 o superior (`python --version`), no hay que instalar librerías.

    python main.py analizar /var/log/auth.log
    python main.py panel

El panel abre en http://127.0.0.1:8000

Otros comandos:

    python main.py alertas
    python main.py estado 1 resuelto
    python main.py reporte

También acepta CSV con las columnas `fecha,usuario,ip,resultado` (resultado: ok o fail).

Los reportes se guardan en la carpeta `reportes/`, dentro de la carpeta desde donde se ejecuta el comando: `incidentes.csv`, `eventos.csv` e `informe.md`.

En Windows se puede probar con un CSV como este:

    fecha,usuario,ip,resultado
    2026-01-15T10:00:00,ana,10.0.0.5,fail

## Capturas

Hechas con datos de ejemplo.

![Panel](docs/panel.png)

![Filtro por estado](docs/filtro.png)

El panel no tiene usuarios ni contraseña, es solo para uso local. No exponerlo a Internet.

## Reglas

- Fuerza bruta: 5 o más fallos de una IP en 10 minutos.
- Rociado de contraseñas: 4 o más usuarios distintos desde una IP en 10 minutos.
- Acceso comprometido: un ingreso correcto después de 5 o más fallos.

Los valores se cambian con `--umbral`, `--ventana` y `--usuarios`.

## Pruebas

    python -m unittest discover -s tests -t . -v

## Limitaciones

No bloquea IPs ni vigila en tiempo real.
