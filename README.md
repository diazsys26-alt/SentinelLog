# SentinelLog

Detector de amenazas en registros de inicio de sesión. Lee `auth.log` (SSH) o CSV, encuentra ataques de fuerza bruta, rociado de contraseñas y accesos comprometidos, y los gestiona como incidentes desde la terminal o un panel web local. Python y SQLite, sin dependencias externas.

## Inicio rápido
```bash
python main.py analizar samples/auth.log --anio 2026
python main.py panel            # http://127.0.0.1:8000
```
Requiere Python 3.9 o superior.

```
Eventos nuevos: 17 | líneas ignoradas: 0 | incidentes nuevos: 4
[CRITICA] #4 acceso_comprometido desde 203.0.113.45 (8 fallos, 2026-12-13T02:11:00)
[ALTA] #2 rociado_contrasenas desde 198.51.100.23 (6 fallos, 2026-12-13T03:01:00)
[MEDIA] #1 fuerza_bruta desde 198.51.100.23 (6 fallos, 2026-12-13T03:01:00)
[MEDIA] #3 fuerza_bruta desde 203.0.113.45 (8 fallos, 2026-12-13T02:10:01)
```

## Comandos
| Comando | Qué hace |
|---|---|
| `analizar <archivo> [--anio] [--umbral] [--ventana] [--usuarios]` | Importa eventos y detecta incidentes |
| `alertas` | Lista los incidentes abiertos |
| `estado <id> <abierto\|investigando\|resuelto\|falso_positivo>` | Cambia el estado de un incidente |
| `reporte` | Crea `reportes/incidentes.csv`, `eventos.csv` e `informe.md` |
| `panel [--puerto]` | Abre el panel web local |

Opción global: `--db` (por defecto `sentinel.db`).

## Reglas de detección
| Regla | Condición (por defecto) | Severidad |
|---|---|---|
| Fuerza bruta | 5 o más fallos por IP en 10 min | media (alta con 20 o más) |
| Rociado de contraseñas | 4 o más usuarios distintos por IP en 10 min | alta |
| Acceso comprometido | éxito tras 5 o más fallos en 10 min | crítica |

Los umbrales se cambian con `--umbral`, `--ventana` (minutos) y `--usuarios`.

Cada evento recibe un riesgo: `bajo` (acceso correcto), `medio` (fallo aislado), `alto` (fallo dentro de un ataque) o `critico` (acceso tras un ataque).

## Cómo funciona
1. `parser.py` convierte cada línea en un evento y descarta las inválidas (cuenta cuántas).
2. `detector.py` agrupa los fallos por IP en episodios y mide los máximos con una ventana de tiempo deslizante.
3. `db.py` guarda todo en SQLite. Analizar el mismo archivo dos veces no duplica eventos ni incidentes, y un incidente resuelto se reabre si el ataque continúa.

## Seguridad
- El panel escucha solo en `127.0.0.1`, valida el encabezado `Host` y protege el cambio de estado con un token por sesión.
- Todo el texto que viene de los registros se escapa en el HTML.
- Los CSV neutralizan fórmulas (`=`, `+`, `-`, `@`) para que Excel no las ejecute.

## Formatos de entrada
- **auth.log:** líneas `sshd` con `Failed password` o `Accepted password/publickey`.
- **CSV:** `fecha,usuario,ip,resultado`, con la fecha en formato ISO y `ok` o `fail`.

## Estructura
```
main.py            comandos
sentinel/          parser, detector, db, reports, dashboard
samples/auth.log   registro de ejemplo
tests/             pruebas
```

## Pruebas
```bash
python -m unittest discover -s tests -t .
```

## Limitaciones
Solo lee líneas SSH de `auth.log` y CSV. No bloquea IP ni vigila en tiempo real. Los registros contienen datos personales: usa los tuyos o con autorización.

## Licencia
MIT.
