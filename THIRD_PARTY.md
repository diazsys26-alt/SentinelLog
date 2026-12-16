# Software y componentes de terceros

SentinelLog se distribuye bajo licencia [MIT](LICENSE). Este documento resume el software de terceros que usa o adapta. Cada componente conserva su propia licencia.

## Dependencias del frontend

Instaladas con `npm ci` (versiones exactas en `frontend/package-lock.json`).

| Paquete | Licencia | Uso |
|---|---|---|
| [React](https://react.dev) / react-dom | MIT | Interfaz |
| [Motion](https://motion.dev) | MIT | Animaciones |
| [Hugeicons](https://hugeicons.com) (`@hugeicons/react`, `@hugeicons/core-free-icons`) | MIT | Iconografía |
| [Vite](https://vite.dev) y `@vitejs/plugin-react` | MIT | Compilación y servidor de desarrollo |

El backend usa únicamente la biblioteca estándar de Python.

## Componentes de interfaz

Los componentes de `frontend/src/components/` se integraron y adaptaron para SentinelLog.

| Componente | Función en SentinelLog | Origen |
|---|---|---|
| MagicBento | Tarjetas de métricas con spotlight y brillo de borde | [React Bits](https://reactbits.dev/components/magic-bento) |
| AgentGate | Control de permiso para exportar reportes | [React Bits](https://reactbits.dev/micro/agent-gate) |
| ActivityRibbon | Gráfica horaria interactiva alimentada por `/api/overview` | Adaptación del componente de [React Bits](https://reactbits.dev/micro/activity-ribbon) |
| TechText | Wordmark animado | Componente de animación de texto |
| BranchedMenu | Navegación lateral ramificada | Componente de navegación |
| GlideSelect | Selectores de periodo, filtros y estado | Componente de selección |
| ContextMeter | Composición del registro (correctos vs. fallidos) | Componente de medición |

### Nota sobre la licencia de React Bits

Según su repositorio oficial, React Bits se publica bajo **MIT + Commons Clause**. La Commons Clause restringe la *venta* del software (ofrecer por una tarifa un producto o servicio cuyo valor derive sustancialmente de él). SentinelLog es de uso libre, pero **si piensas comercializarlo, revisa primero los términos vigentes** en <https://github.com/DavidHDev/react-bits>.

## Datos de ejemplo

`tests/auth_prueba.log` es un log sintético. Las direcciones IP pertenecen a los rangos reservados para documentación (RFC 5737: `203.0.113.0/24`, `198.51.100.0/24`) y no corresponden a sistemas reales.
