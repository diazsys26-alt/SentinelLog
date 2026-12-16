# SentinelLog — Interactive SOC Dashboard

**Analizador local de eventos de seguridad con dashboard SOC interactivo.**

SentinelLog es una herramienta desarrollada en Python y React para analizar registros de autenticación SSH y archivos CSV, detectar actividad sospechosa y gestionar incidentes desde un panel de seguridad local.

Permite identificar patrones como fuerza bruta, password spraying y accesos potencialmente comprometidos, manteniendo los datos en el propio equipo.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![React](https://img.shields.io/badge/React-19-61DAFB)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Dashboard

![Resumen general de SentinelLog](docs/01-resumen.png)

## Características principales

- **Detección de amenazas:** identificación de fuerza bruta, password spraying y accesos sospechosos.
- **Análisis de registros:** soporte para logs SSH y archivos CSV personalizados.
- **Dashboard interactivo:** métricas, gráficos, filtros y actividad de seguridad.
- **Gestión de incidentes:** seguimiento de estados abierto, investigando, resuelto y falso positivo.
- **Evidencias:** consulta de eventos relacionados con cada incidente.
- **Exportación de informes:** generación de archivos CSV y Markdown dentro de un ZIP autorizado.
- **Base de datos SQLite:** almacenamiento local de eventos e incidentes.
- **Privacidad:** procesamiento local, sin enviar registros a servicios externos.
- **CLI:** ejecución de análisis y consultas desde la terminal.
- **Panel de respaldo:** interfaz ligera en JavaScript cuando no está compilado el frontend React.

## Capturas de pantalla

### Analítica de seguridad

![Analítica de actividad](docs/02-analitica.png)

### Gestión de incidentes

![Gestión de incidentes](docs/03-incidentes.png)

### Evidencias de incidentes

![Detalle de incidente](docs/04-detalle-incidente.png)

### Exportación de informes

![Exportación de informes](docs/05-exportacion.png)

### Diseño adaptable

![Vista móvil](docs/06-movil.png)

---

## Tecnologías utilizadas

| Tecnología | Uso |
|---|---|
| Python 3.9+ | Motor de análisis y backend |
| React 19 | Interfaz del dashboard |
| Vite | Desarrollo y compilación del frontend |
| SQLite | Persistencia de datos |
| JavaScript | Interactividad y panel de respaldo |
| HTML / CSS | Estructura y estilos |
| Git / GitHub | Control de versiones |

## Arquitectura del proyecto

```text
SentinelLog/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── docs/
│   ├── 01-resumen.png
│   ├── 02-analitica.png
│   ├── 03-incidentes.png
│   ├── 04-detalle-incidente.png
│   ├── 05-exportacion.png
│   └── 06-movil.png
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── style.css
│   ├── package.json
│   └── vite.config.js
│
├── sentinel/
│   ├── fallback/
│   ├── dashboard.py
│   ├── db.py
│   ├── detector.py
│   ├── parser.py
│   ├── reports.py
│   └── webapp.py
│
├── tests/
│
├── main.py
├── iniciar_panel.bat
├── iniciar_panel.ps1
├── SECURITY.md
├── THIRD_PARTY.md
└── README.md
```

### Flujo de procesamiento

```text
Logs SSH / CSV
      |
      v
    Parser
      |
      v
  SQLite Database
      |
      v
 Threat Detector
      |
      v
  Incident Manager
      |
      v
  Local Python API
      |
      v
 React SOC Dashboard
```

## Requisitos

- Windows, Linux o macOS.
- Python 3.9 o superior.
- Node.js 20.19+ o 22.12+ para compilar el frontend.
- npm.

El motor Python utiliza la biblioteca estándar y SQLite integrado. No requiere dependencias externas de Python para el funcionamiento básico.

## Instalación y ejecución

### 1. Clonar el repositorio

```bash
git clone https://github.com/diazsys26-alt/SentinelLog.git
cd SentinelLog
```

### 2. Windows

Ejecuta:

```powershell
.\iniciar_panel.ps1
```

También puedes iniciar el proyecto haciendo doble clic en:

```text
iniciar_panel.bat
```

Los scripts preparan el frontend y levantan el servidor local. Si Node.js no está disponible, se utiliza el panel de respaldo.

### 3. Linux / macOS

```bash
cd frontend
npm ci
npm run build
cd ..
python3 main.py panel
```

Abre el dashboard en:

```text
http://127.0.0.1:8000
```

## Uso de la CLI

Analizar un archivo de registros:

```bash
python main.py analizar archivo.log --anio 2026
```

Consultar incidentes abiertos:

```bash
python main.py alertas
```

Consultar el estado de un incidente:

```bash
python main.py estado 1 investigando
```

Generar un informe:

```bash
python main.py reporte
```

Iniciar el dashboard:

```bash
python main.py panel
```

Consultar las opciones disponibles:

```bash
python main.py --help
```

En Linux y macOS utiliza `python3` en lugar de `python`.

## Reglas de detección

| Tipo de detección | Condición predeterminada |
|---|---|
| Fuerza bruta | 5 o más fallos desde una IP en 10 minutos |
| Password spraying | 4 o más usuarios distintos desde una IP en 10 minutos |
| Acceso comprometido | Acceso correcto después de 5 o más fallos desde la misma IP en la ventana |

Los umbrales pueden configurarse durante el análisis.

## API local

El backend proporciona endpoints HTTP locales para consultar métricas, gestionar incidentes y exportar informes.

| Método | Endpoint | Función |
|---|---|---|
| GET | `/api/session` | Obtener token de sesión |
| GET | `/api/overview` | Consultar métricas |
| GET | `/api/incidents` | Listar incidentes |
| GET | `/api/incidents/{id}` | Consultar evidencias |
| POST | `/api/incidents/{id}/status` | Actualizar estado |
| POST | `/api/permissions/export` | Autorizar exportación |
| POST | `/api/reports/export` | Descargar informes |
| GET | `/health` | Comprobar estado |

Las operaciones que modifican datos requieren el token de sesión correspondiente.

## Pruebas

Ejecutar la suite automatizada:

```bash
python -m unittest discover -s tests -t . -v
```

El proyecto incorpora GitHub Actions para ejecutar pruebas automatizadas y comprobar la compilación del frontend.

## Seguridad y privacidad

- El servidor escucha únicamente en `127.0.0.1`.
- Se valida la cabecera Host.
- Las operaciones de modificación requieren protección CSRF.
- Los archivos estáticos están restringidos a sus directorios permitidos.
- Los datos de los registros se tratan como contenido no confiable.
- Los CSV exportados neutralizan fórmulas potencialmente peligrosas.
- La exportación de informes requiere autorización mediante AgentGate.

**Importante:** SentinelLog está diseñado para uso local individual. No expongas el servidor directamente a Internet ni lo consideres un reemplazo de una plataforma SIEM empresarial.

Para reportar vulnerabilidades, consulta [SECURITY.md](SECURITY.md).

## Limitaciones

- Analiza archivos proporcionados por el usuario; no realiza vigilancia continua de logs en tiempo real.
- No bloquea direcciones IP.
- No consulta servicios externos de inteligencia de amenazas.
- No sustituye un SIEM empresarial.
- Está diseñado para un único usuario local.

## Dependencias de terceros

La interfaz utiliza React, Motion, Hugeicons y componentes basados en React Bits.

Consulta [THIRD_PARTY.md](THIRD_PARTY.md) para conocer las atribuciones y licencias correspondientes.

## Autor

**Adriano Diaz**

Estudiante de Ingeniería de Sistemas interesado en desarrollo de software, ciberseguridad e inteligencia artificial.

GitHub: [@diazsys26-alt](https://github.com/diazsys26-alt)

## Licencia

Este proyecto se distribuye bajo la licencia MIT. Consulta el archivo [LICENSE](LICENSE).
