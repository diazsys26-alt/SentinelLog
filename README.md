<div align="center">

# SentinelLog

**Detector local de amenazas de autenticación con panel SOC interactivo.**

Analiza logs de SSH y CSV, detecta fuerza bruta, password spraying y accesos comprometidos,
y gestiona los incidentes desde un dashboard que funciona 100 % en tu equipo.

![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![React 19](https://img.shields.io/badge/react-19-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/storage-SQLite-003B57?logo=sqlite&logoColor=white)
![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)
![Procesamiento local](https://img.shields.io/badge/procesamiento-100%25%20local-0ea5a4)

<img src="docs/01-resumen.png" alt="Panel SOC de SentinelLog: resumen de seguridad" width="900">

</div>

---

## Características

- **Detección basada en reglas** de tres patrones de ataque sobre autenticaciones (ver [Reglas de detección](#reglas-de-detección)), con umbrales configurables.
- **Entrada flexible**: logs SSH (`auth.log` / `journalctl`, formato syslog o ISO 8601) y CSV propios.
- **Persistencia en SQLite**: eventos, incidentes y estados de seguimiento. Importar el mismo archivo dos veces no duplica datos.
- **Dashboard React** con métricas reales (sin cifras de demostración), gráficas interactivas, filtros y panel de evidencias por incidente.
- **Gestión de incidentes**: estados `abierto`, `investigando`, `resuelto` y `falso_positivo`, guardados en la base de datos.
- **Exportación controlada**: ZIP con `incidentes.csv`, `eventos.csv` e `informe.md`, protegido por un control de permiso (AgentGate) y con neutralización de fórmulas para abrir los CSV en Excel con seguridad.
- **Privacidad por diseño**: el servidor escucha solo en `127.0.0.1` y ningún dato sale de tu máquina.
- **Panel de respaldo** ligero en JavaScript puro que se activa automáticamente si no compilaste el frontend React.
- **CLI completa** para automatizar análisis, consultar alertas y cambiar estados desde la terminal.

## Capturas

<table>
  <tr>
    <td width="50%"><img src="docs/02-analitica.png" alt="Analítica de actividad con gráfica horaria interactiva"><br><sub><b>Analítica</b>: picos horarios, volumen por día, severidades y orígenes con más fallos.</sub></td>
    <td width="50%"><img src="docs/03-incidentes.png" alt="Gestión de incidentes con filtros y estados"><br><sub><b>Incidentes</b>: filtros por estado, severidad y búsqueda; el seguimiento se guarda en SQLite.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/04-detalle-incidente.png" alt="Detalle de incidente con eventos relacionados y registro original"><br><sub><b>Evidencia</b>: eventos relacionados y línea original del log de cada incidente.</sub></td>
    <td width="50%"><img src="docs/05-exportacion.png" alt="Centro de reportes con exportación autorizada"><br><sub><b>Reportes</b>: la descarga requiere autorización explícita (una vez o durante la sesión).</sub></td>
  </tr>
</table>

<details>
<summary><b>Vista móvil</b></summary>
<br>
<img src="docs/06-movil.png" alt="Dashboard en un teléfono" width="300">
</details>

## Requisitos

| Componente | Versión | Para qué |
|---|---|---|
| Python | 3.9 o superior | Motor de detección, API local y CLI (solo biblioteca estándar) |
| Node.js | 20.19+ o 22.12+ | Solo para compilar el frontend React |

El motor no tiene dependencias de Python externas: SQLite viene incluido con Python.

## Inicio rápido

### Windows

```powershell
git clone https://github.com/TU_USUARIO/sentinellog.git
cd sentinellog
.\iniciar_panel.ps1
```

El script instala las dependencias de npm la primera vez, compila el dashboard y levanta el servidor. Si PowerShell bloquea la ejecución de scripts, haz doble clic en `iniciar_panel.bat`, que ya incluye el permiso necesario. Si Node.js no está instalado, se inicia el panel de respaldo.

### Linux / macOS

```bash
git clone https://github.com/TU_USUARIO/sentinellog.git
cd sentinellog
(cd frontend && npm ci && npm run build)
python3 main.py panel
```

Abre **http://127.0.0.1:8000**. Con la base de datos vacía el panel mostrará estados vacíos; carga datos en el siguiente paso.

### Probar con datos de ejemplo

El repositorio incluye un log SSH de prueba con un ataque de fuerza bruta, un password spraying y un acceso comprometido:

```bash
python main.py analizar tests/auth_prueba.log --anio 2026
```

Después pulsa **Actualizar** en el dashboard (o espera al refresco automático de 15 s).

## Uso de la línea de comandos

```bash
python main.py analizar <archivo> [--anio AAAA] [--umbral N] [--ventana MIN] [--usuarios N]
python main.py alertas                 # incidentes abiertos
python main.py estado <id> <estado>    # abierto | investigando | resuelto | falso_positivo
python main.py reporte                 # genera CSV e informe en reportes/
python main.py panel [--puerto 8000]   # dashboard web local
python main.py --db otra.db <comando>  # usar otra base de datos
```

> En Linux y macOS usa `python3` en lugar de `python`.

### Formatos de entrada

**Log SSH** (`/var/log/auth.log`, `journalctl -u ssh`). Se reconocen intentos `Failed` y `Accepted` por contraseña o clave pública, con fecha syslog (`Dec 13 02:10:01`; usa `--anio` si el log no incluye año) o ISO 8601.

**CSV** con encabezado `fecha,usuario,ip,resultado`, donde `resultado` es `ok` o `fail`:

```csv
fecha,usuario,ip,resultado
2026-12-13T02:10:01,root,203.0.113.45,fail
2026-12-13T02:11:00,root,203.0.113.45,ok
```

Las líneas inválidas se ignoran y se informa cuántas fueron.

## Reglas de detección

| Detección | Condición (valores por defecto) | Severidad |
|---|---|---|
| **Fuerza bruta** | 5 o más fallos desde una misma IP en 10 minutos | Media; Alta a partir de 4 × el umbral (20 fallos) |
| **Password spraying** | 4 o más usuarios distintos desde una IP en 10 minutos | Alta |
| **Acceso comprometido** | Un acceso correcto tras 5 o más fallos de la misma IP en la ventana | Crítica |

Los umbrales se ajustan por comando:

```bash
python main.py analizar accesos.csv --umbral 5 --ventana 10 --usuarios 4
```

Si un nuevo análisis se solapa con un incidente existente, ambos se **fusionan** conservando el estado de seguimiento (un incidente `resuelto` se reabre si aparece actividad posterior).

## API local

Todas las rutas viven bajo `127.0.0.1`. Las peticiones `POST` requieren el token de sesión obtenido en `/api/session`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/session` | Token CSRF de la sesión local |
| `GET` | `/api/overview?period=7d\|30d` | Métricas, series temporales, severidades, IPs y actividad reciente |
| `GET` | `/api/incidents` | Lista con filtros `state`, `severity` y `q` |
| `GET` | `/api/incidents/{id}` | Incidente y eventos de evidencia |
| `POST` | `/api/incidents/{id}/status` | Cambia el estado del incidente |
| `POST` | `/api/permissions/export` | Decisión de AgentGate sobre la exportación |
| `POST` | `/api/reports/export` | Descarga el ZIP autorizado |
| `GET` | `/health` | Comprobación de estado |

## Seguridad y privacidad

- El servidor **solo escucha en `127.0.0.1`** y valida la cabecera `Host` (mitiga DNS rebinding).
- Las operaciones que modifican datos exigen un **token CSRF** aleatorio por sesión, y el cuerpo de las peticiones está limitado a 8 KB.
- El servido de archivos estáticos no permite salir de su carpeta (*path traversal*).
- Los datos procedentes de los logs se tratan como texto: React escapa por defecto y el panel de respaldo usa una función de escape explícita.
- Los CSV exportados **neutralizan fórmulas** (`=`, `+`, `-`, `@`) para evitar la inyección de fórmulas al abrirlos en Excel.
- AgentGate controla el flujo de exportación dentro de la interfaz local. **No es un sistema multiusuario** ni sustituye la seguridad del sistema operativo.

> **No expongas este servidor a Internet.** Está pensado para uso local de un solo usuario. Para reportar una vulnerabilidad consulta [SECURITY.md](SECURITY.md).

## Arquitectura

```
sentinellog/
├── main.py                  # CLI (argparse)
├── sentinel/
│   ├── parser.py            # lectura y normalización de logs SSH y CSV
│   ├── detector.py          # reglas de detección y fusión de incidentes
│   ├── db.py                # esquema SQLite y gestión de estados
│   ├── reports.py           # exportación CSV / Markdown
│   ├── webapp.py            # API HTTP local + servidor del frontend
│   ├── dashboard.py         # panel HTML clásico (módulo heredado)
│   └── fallback/            # panel ligero de respaldo (JS puro)
├── frontend/                # app React + Vite (compila a sentinel/static/)
│   └── src/components/      # MagicBento, AgentGate, ActivityRibbon, ...
├── tests/                   # pruebas automatizadas (unittest)
└── docs/                    # capturas del README
```

El flujo es: **log / CSV → parser → SQLite → detector → incidentes → API local → dashboard**.
El dashboard lee los datos ya guardados; se refresca solo cada 15 s y bajo demanda.

## Desarrollo

Con el servidor Python en una terminal y Vite en otra, el frontend recarga en caliente:

```bash
python main.py panel          # terminal 1 (API en :8000)
cd frontend && npm install    # terminal 2
npm run dev                   # http://127.0.0.1:5173, /api se reenvía al puerto 8000
```

### Pruebas

```bash
python -m unittest discover -s tests -t . -v
```

La suite cubre el parser, el detector (umbrales, ventanas, fusión de incidentes), la exportación segura de CSV, la capa de datos de la API y el servidor HTTP (incluido el panel de respaldo). El repositorio incluye un workflow de GitHub Actions que ejecuta las pruebas en Python 3.9 a 3.13 y compila el frontend en cada *push* y *pull request*.

### Conservar tus datos al actualizar

La base `sentinel.db` se crea en la carpeta del proyecto y **no se versiona** (está en `.gitignore`). Antes de reemplazar una instalación anterior, cierra SentinelLog y copia `sentinel.db` a la nueva carpeta.

## Limitaciones

- Analiza los archivos que le proporcionas; **no vigila logs en tiempo real**. El refresco automático solo relee lo ya guardado en SQLite.
- No bloquea IPs, no sustituye a un SIEM y no consulta fuentes externas de *threat intelligence*.
- Diseñado para un único usuario local, sin autenticación propia.
- En un acceso comprometido, la evidencia relacionada muestra el acceso correcto; los fallos previos se resumen en el contador de intentos.

## Créditos y licencia

El código de SentinelLog se distribuye bajo licencia [MIT](LICENSE).

La interfaz integra componentes animados basados en [React Bits](https://reactbits.dev) y usa React, Motion y Hugeicons. Consulta [THIRD_PARTY.md](THIRD_PARTY.md) para el detalle de atribuciones y licencias de terceros.
