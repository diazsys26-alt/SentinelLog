import { useEffect, useMemo, useState } from 'react';
import MagicBento from './components/MagicBento.jsx';
import AgentGate from './components/AgentGate.jsx';
import ActivityRibbon from './components/ActivityRibbon.jsx';
import TechText from './components/TechText.jsx';
import BranchedMenu from './components/BranchedMenu.jsx';
import GlideSelect from './components/GlideSelect.jsx';
import ContextMeter from './components/ContextMeter.jsx';

const STATUS_OPTIONS = [
  { value: 'abierto', label: 'Abierto', tag: 'Pendiente' },
  { value: 'investigando', label: 'Investigando', tag: 'En curso' },
  { value: 'resuelto', label: 'Resuelto', tag: 'Cerrado' },
  { value: 'falso_positivo', label: 'Falso positivo', tag: 'Descartado' },
];
const SEVERITY_OPTIONS = [
  { value: '', label: 'Todas', tag: 'Severidad' },
  { value: 'critica', label: 'Crítica', tag: 'Urgente' },
  { value: 'alta', label: 'Alta', tag: 'Elevada' },
  { value: 'media', label: 'Media', tag: 'Moderada' },
];
const PERIOD_OPTIONS = [
  { value: '7d', label: '7 días', tag: 'Semanal' },
  { value: '30d', label: '30 días', tag: 'Mensual' },
];
const STATUS_LABELS = Object.fromEntries(STATUS_OPTIONS.map(item => [item.value, item.label]));
const SEVERITY_LABELS = { critica: 'Crítica', alta: 'Alta', media: 'Media' };
const TYPE_LABELS = {
  fuerza_bruta: 'Fuerza bruta',
  rociado_contrasenas: 'Password spraying',
  acceso_comprometido: 'Acceso comprometido',
};
const fmt = value => Number(value || 0).toLocaleString('es-PE');
const dateFmt = value => {
  if (!value) return '—';
  const parsed = new Date(value.replace(' ', 'T'));
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString('es-PE', { dateStyle: 'medium', timeStyle: 'short' });
};

async function requestJson(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Error HTTP ${response.status}`);
  return data;
}

function Icon({ children }) {
  return <span className="mini-icon" aria-hidden="true">{children}</span>;
}

function DailyBars({ data = [] }) {
  const max = Math.max(1, ...data.map(point => Number(point.events) || 0));
  return (
    <div className="daily-bars" role="img" aria-label="Eventos registrados por día">
      {data.map(point => (
        <div className="daily-bar-slot" key={point.date} title={`${point.date}: ${point.events} eventos, ${point.failed} fallos`}>
          <div className="daily-bar-track">
            <div className="daily-bar-total" style={{ height: `${Math.max(3, (point.events / max) * 100)}%` }}>
              <div className="daily-bar-failed" style={{ height: `${point.events ? (point.failed / point.events) * 100 : 0}%` }} />
            </div>
          </div>
          <span>{point.label}</span>
          <small>{fmt(point.events)}</small>
        </div>
      ))}
    </div>
  );
}

function EmptyState({ children }) {
  return <div className="empty-state"><span className="empty-mark">⌁</span>{children}</div>;
}

export default function App() {
  const [csrf, setCsrf] = useState('');
  const [overview, setOverview] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [period, setPeriod] = useState('7d');
  const [statusFilter, setStatusFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [query, setQuery] = useState('');
  const [activeNav, setActiveNav] = useState('overview');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [detail, setDetail] = useState(null);
  const [permission, setPermission] = useState({ decision: null, scope: 'once' });
  const [exporting, setExporting] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [selectedHour, setSelectedHour] = useState(null);

  const metrics = overview?.metrics || {};
  const hasEvents = Boolean(metrics.events);

  const load = async () => {
    setBusy(true);
    try {
      const [snapshot, incidentData] = await Promise.all([
        requestJson(`/api/overview?period=${period}`),
        requestJson(`/api/incidents?state=${encodeURIComponent(statusFilter)}&severity=${encodeURIComponent(severityFilter)}&q=${encodeURIComponent(query)}`),
      ]);
      setOverview(snapshot);
      setIncidents(incidentData.items || []);
      setLastUpdated(new Date());
      setError('');
    } catch (err) {
      setError(err.message || 'No se pudo conectar con SentinelLog.');
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    let active = true;
    requestJson('/api/session')
      .then(session => { if (active) setCsrf(session.token); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!detail) return undefined;
    const onKey = event => { if (event.key === 'Escape') setDetail(null); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [detail]);

  useEffect(() => {
    const timer = window.setTimeout(load, query ? 240 : 0);
    return () => window.clearTimeout(timer);
    // load is intentionally driven by the visible filters.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [period, statusFilter, severityFilter, query]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      requestJson(`/api/overview?period=${period}`)
        .then(setOverview)
        .catch(() => {});
      requestJson(`/api/incidents?state=${encodeURIComponent(statusFilter)}&severity=${encodeURIComponent(severityFilter)}&q=${encodeURIComponent(query)}`)
        .then(data => setIncidents(data.items || []))
        .catch(() => {});
      setLastUpdated(new Date());
    }, 15000);
    return () => window.clearInterval(timer);
  }, [period, statusFilter, severityFilter, query]);

  const metricCards = useMemo(() => {
    const data = [
      { id: 'total', label: 'EVENTOS ANALIZADOS', value: metrics.events, detail: `${fmt(metrics.success)} ${metrics.success === 1 ? 'autenticación correcta' : 'autenticaciones correctas'}`, icon: '⌁', span: 2, tone: 'cyan' },
      { id: 'failed', label: 'INTENTOS FALLIDOS', value: metrics.failed, detail: `${metrics.failure_rate ?? 0}% del registro`, icon: '↗', tone: 'amber' },
      { id: 'active', label: 'INCIDENTES ACTIVOS', value: metrics.active_incidents, detail: `${metrics.critical_active || 0} ${metrics.critical_active === 1 ? 'crítico pendiente' : 'críticos pendientes'}`, icon: '⚑', tone: 'violet' },
      { id: 'ips', label: 'IPS OBSERVADAS', value: metrics.unique_ips, detail: 'Orígenes únicos en los logs', icon: '◎', tone: 'green' },
      { id: 'success', label: 'TASA DE ACCESO', value: `${metrics.success_rate ?? 0}%`, detail: 'Autenticaciones correctas', icon: '✓', span: 2, tone: 'blue' },
    ];
    return data.map(card => ({
      id: card.id,
      label: card.label,
      colSpan: card.span || 1,
      content: (
        <div className={`metric-bento-content tone-${card.tone}`}>
          <div className="metric-bento-top"><span>{card.label}</span><b>{card.icon}</b></div>
          <div className="metric-bento-number">{fmtValue(card.value)}</div>
          <div className="metric-bento-detail">{card.detail}</div>
        </div>
      ),
    }));
  }, [metrics.events, metrics.success, metrics.failed, metrics.failure_rate, metrics.active_incidents, metrics.critical_active, metrics.unique_ips, metrics.success_rate]);

  const contextItems = useMemo(() => [
    { label: 'Accesos correctos', tokens: metrics.success || 0, color: '#49d6ad' },
    { label: 'Intentos fallidos', tokens: metrics.failed || 0, color: '#ffb45e' },
  ], [metrics.success, metrics.failed]);

  const handleStatus = async (id, estado) => {
    try {
      await requestJson(`/api/incidents/${id}/status`, {
        method: 'POST', body: JSON.stringify({ token: csrf, estado }),
      });
      await load();
      if (detail?.id === id) {
        const updated = await requestJson(`/api/incidents/${id}`);
        setDetail(updated);
      }
    } catch (err) { setError(err.message); }
  };

  const openDetail = async id => {
    try {
      setDetail(await requestJson(`/api/incidents/${id}`));
    } catch (err) { setError(err.message); }
  };

  const handlePermission = async (decision, scope) => {
    setPermission({ decision, scope });
    if (!csrf) return;
    try {
      await requestJson('/api/permissions/export', {
        method: 'POST', body: JSON.stringify({ token: csrf, decision, scope }),
      });
    } catch (err) { setError(err.message); }
  };

  const exportReports = async () => {
    if (permission.decision !== 'allow' || !csrf) return;
    setExporting(true);
    try {
      const response = await fetch('/api/reports/export', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token: csrf }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.error || `Error HTTP ${response.status}`);
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'sentinellog-reportes.zip';
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1500);
      if (permission.scope === 'once') {
        setPermission({ decision: null, scope: 'once' });
        await requestJson('/api/permissions/export', {
          method: 'POST', body: JSON.stringify({ token: csrf, decision: null, scope: 'once' }),
        });
      }
      setError('');
    } catch (err) { setError(err.message); }
    finally { setExporting(false); }
  };

  const navigate = value => {
    setActiveNav(value);
    const target = document.getElementById(value);
    target?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  if (!overview && error && !busy) {
    return <div className="boot-error"><div className="boot-logo">⌁</div><h1>SentinelLog</h1><p>{error}</p><button className="action-button" onClick={load}>Reintentar conexión</button><small>Comprueba que el servidor Python esté abierto en 127.0.0.1:8000.</small></div>;
  }

  return (
    <div className="app-shell">
      <div className="ambient ambient-one" /><div className="ambient ambient-two" />
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-emblem"><span>⌁</span><i /></div>
          <div><strong>SENTINEL<span>LOG</span></strong><small>AUTH SECURITY PLATFORM</small></div>
        </div>
        <div className="sidebar-status"><i className="status-pulse" /><span>MOTOR LOCAL</span><b>OPERATIVO</b></div>
        <div className="nav-caption">ESPACIO DE TRABAJO</div>
        <BranchedMenu
          items={[
            { label: 'VISIÓN GENERAL', children: [
              { value: 'overview', label: 'Resumen del SOC' },
              { value: 'analytics', label: 'Analítica de actividad' },
            ] },
            { label: 'OPERACIONES', children: [
              { value: 'incidents', label: 'Gestión de incidentes' },
              { value: 'reports', label: 'Centro de reportes' },
            ] },
          ]}
          defaultOpen={[0, 1]}
          defaultActive="overview"
          color="#b5c5db" accentColor="#59dbea" lineColor="#26364d"
          width={232} rowHeight={39} indent={45} trunk={15} radius={11}
          onSelect={navigate}
        />
        <div className="sidebar-bottom">
          <div className="privacy-lock">◈ <span>Procesamiento local</span></div>
          <p>Los registros permanecen en tu equipo. No se envían a servicios externos.</p>
          <span className="build-tag">SENTINELLOG / 2.0</span>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-brand">
            <div className="wordmark"><TechText text="SENTINELLOG" fontWeight={750} fontSize={82} letterSpacing={-0.075} color="#e6f5ff" accentColor="#55dce9" reach={145} specks={12} reveal="letter" clickKick guides={false} style={{ width: 330, height: 56 }} /></div>
            <div className="topbar-subtitle">SECURITY OPERATIONS CENTER <span>·</span> AUTHENTICATION INTELLIGENCE</div>
          </div>
          <div className="topbar-tools">
            <div className="data-status"><i className="status-pulse" /><span>SQLITE SYNC</span></div>
            <button className={`refresh-button ${busy ? 'is-loading' : ''}`} onClick={load} disabled={busy} title="Actualizar panel">⟳ <span>Actualizar</span></button>
          </div>
        </header>

        {error && <div className="inline-alert" role="alert"><span>!</span>{error}<button onClick={() => setError('')} aria-label="Cerrar">×</button></div>}

        <section id="overview" className="section-block overview-section">
          <div className="section-heading">
            <div><div className="eyebrow">CENTRO DE OPERACIONES / OVERVIEW</div><h1>Estado de seguridad<span className="heading-period">.</span></h1><p>Resumen operativo construido a partir de los eventos guardados en SQLite.</p></div>
            <div className="updated-label"><span>ÚLTIMA ACTUALIZACIÓN</span><b>{lastUpdated ? lastUpdated.toLocaleTimeString('es-PE') : '—'}</b><small>{busy ? 'Actualizando datos…' : 'Auto-refresh · 15 s'}</small></div>
          </div>

          <MagicBento
            items={metricCards}
            columns={4}
            rowHeight={145}
            gap={12}
            radius={20}
            enableBorderGlow={true}
            enableSpotlight={true}
            spotlightRadius={300}
            clickEffect={true}
            theme="dark"
            glowColor="#57dce8"
            textAutoHide={false}
            intro={true}
          />
        </section>

        <section id="analytics" className="section-block analytics-section">
          <div className="section-heading compact-heading">
            <div><div className="eyebrow">TELEMETRÍA / TENDENCIAS</div><h2>Actividad y patrones</h2><p>Explora los picos de autenticación y compara la actividad registrada.</p></div>
            <div className="period-select"><span>VENTANA</span><GlideSelect options={PERIOD_OPTIONS} value={period} onChange={setPeriod} showTags accentColor="#5bdce8" surfaceColor="#131e2f" highlightColor="#22344c" textColor="#e9f2fc" size="md" radius={11} menuWidth={154} ariaLabel="Periodo de actividad" /></div>
          </div>

          <div className="analytics-grid">
            <article className="surface-card activity-card">
              <div className="surface-heading"><div><h3>Intentos fallidos por hora</h3><p>Tramo de 12 horas del último registro importado</p></div><span className="chart-chip">LIVE DATA</span></div>
              <ActivityRibbon label="Intentos fallidos" unit="eventos" data={overview?.hourly || []} onIndexChange={(index, point) => setSelectedHour(point)} />
              {selectedHour && <div className="selected-hour-note">Seleccionado: <b>{selectedHour.label}</b> · {fmt(selectedHour.value)} fallos · {fmt(selectedHour.events)} eventos</div>}
            </article>
            <article className="surface-card daily-card">
              <div className="surface-heading"><div><h3>Volumen de eventos</h3><p>Fallos frente a accesos correctos</p></div><span className="chart-legend"><i /> Eventos <i className="legend-fail" /> Fallos</span></div>
              <DailyBars data={overview?.timeline || []} />
              <div className="daily-foot"><span>Período analizado</span><b>{period === '7d' ? 'Últimos 7 días de datos' : 'Últimos 30 días de datos'}</b></div>
            </article>
          </div>

          <div className="insight-grid">
            <article className="surface-card severity-card">
              <div className="surface-heading"><div><h3>Incidentes por severidad</h3><p>Distribución de detecciones persistidas</p></div><span className="subtle-count">{fmt(Object.values(overview?.severity || {}).reduce((a, b) => a + b, 0))} TOTAL</span></div>
              <div className="severity-rows">
                {['critica', 'alta', 'media'].map(key => {
                  const count = overview?.severity?.[key] || 0;
                  const total = Math.max(1, Object.values(overview?.severity || {}).reduce((a, b) => a + b, 0));
                  return <div className="severity-row" key={key}><div className={`severity-icon ${key}`}>{key === 'critica' ? '!' : key === 'alta' ? '↑' : '·'}</div><span>{SEVERITY_LABELS[key]}</span><div className="severity-track"><i className={key} style={{ width: `${(count / total) * 100}%` }} /></div><b>{fmt(count)}</b></div>;
                })}
              </div>
              <ContextMeter items={contextItems} limit={Math.max(1, metrics.events || 0)} unit="eventos" title="Composición del registro" segments={36} width="100%" radius={16} duration={360} defaultOpen={false} showRemaining={false} surfaceColor="#131e2f" color="#eff6ff" />
            </article>
            <article className="surface-card origins-card">
              <div className="surface-heading"><div><h3>Orígenes con más fallos</h3><p>IPs ordenadas por intentos fallidos</p></div><span className="subtle-count">TOP 6</span></div>
              <div className="origin-list">
                {(overview?.top_ips || []).length ? overview.top_ips.map((item, index) => {
                  const max = Math.max(1, overview.top_ips[0].failed);
                  return <div className="origin-row" key={item.ip}><span className="origin-rank">0{index + 1}</span><code>{item.ip}</code><div className="origin-track"><i style={{ width: `${(item.failed / max) * 100}%` }} /></div><b>{fmt(item.failed)}</b></div>;
                }) : <EmptyState>Aún no hay intentos fallidos para agrupar por IP.</EmptyState>}
              </div>
            </article>
          </div>
        </section>

        <section id="incidents" className="section-block incidents-section">
          <div className="section-heading compact-heading">
            <div><div className="eyebrow">RESPUESTA A INCIDENTES / CASE MANAGEMENT</div><h2>Gestión de incidentes</h2><p>Abre una detección para consultar evidencia y actualizar su estado.</p></div>
            <span className="incident-counter">{fmt(incidents.length)} <small>{incidents.length === 1 ? 'resultado' : 'resultados'}</small></span>
          </div>
          <article className="surface-card incidents-card">
            <div className="incident-toolbar">
              <div className="toolbar-filters">
                <GlideSelect options={[{ value: '', label: 'Todos los estados' }, ...STATUS_OPTIONS]} value={statusFilter} onChange={setStatusFilter} showTags={false} accentColor="#5bdce8" surfaceColor="#121e30" highlightColor="#22364f" textColor="#eaf3ff" size="md" radius={10} menuWidth={184} ariaLabel="Filtrar por estado" />
                <GlideSelect options={SEVERITY_OPTIONS} value={severityFilter} onChange={setSeverityFilter} showTags accentColor="#5bdce8" surfaceColor="#121e30" highlightColor="#22364f" textColor="#eaf3ff" size="md" radius={10} menuWidth={170} ariaLabel="Filtrar por severidad" />
              </div>
              <label className="incident-search"><span>⌕</span><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Buscar IP, tipo o usuario…" /><kbd> / </kbd></label>
            </div>
            <div className="incident-table-wrap">
              <table className="incident-table">
                <thead><tr><th>SEVERIDAD</th><th>DETECCIÓN</th><th>IP / EVIDENCIA</th><th>FECHA</th><th>SEGUIMIENTO</th><th /></tr></thead>
                <tbody>
                  {incidents.map(item => (
                    <tr key={item.id}>
                      <td><span className={`severity-pill ${item.severidad}`}>{SEVERITY_LABELS[item.severidad] || item.severidad}</span></td>
                      <td><b>{TYPE_LABELS[item.tipo] || item.tipo}</b><small>Incidente #{item.id}</small></td>
                      <td><code>{item.ip}</code><small>{fmt(item.intentos)} fallos · {item.usuarios}</small></td>
                      <td><span>{dateFmt(item.inicio)}</span><small>hasta {dateFmt(item.fin)}</small></td>
                      <td><GlideSelect options={STATUS_OPTIONS} value={item.estado} onChange={value => handleStatus(item.id, value)} showTags={false} accentColor="#5bdce8" surfaceColor="#111d2e" highlightColor="#25384f" textColor="#eaf3ff" size="sm" radius={9} menuWidth={150} ariaLabel={`Cambiar estado incidente ${item.id}`} /></td>
                      <td><button className="view-button" onClick={() => openDetail(item.id)} aria-label={`Ver incidente ${item.id}`}>↗</button></td>
                    </tr>
                  ))}
                  {!incidents.length && <tr><td colSpan="6"><EmptyState>No hay incidentes que coincidan con estos filtros.</EmptyState></td></tr>}
                </tbody>
              </table>
            </div>
            <div className="table-foot"><span>Base local · SQLite</span><span>Los cambios de estado se guardan directamente en la base de datos.</span></div>
          </article>
        </section>

        <section id="reports" className="section-block reports-section">
          <div className="section-heading compact-heading"><div><div className="eyebrow">AUDITORÍA / EXPORTACIÓN</div><h2>Centro de reportes</h2><p>Solicita autorización antes de descargar las evidencias y el resumen de incidentes.</p></div></div>
          <div className="report-grid">
            <article className="surface-card report-info-card">
              <div className="report-art">▤<i /><b /></div>
              <div><h3>Paquete de evidencias</h3><p>Los informes se generan con los datos actuales de SQLite. El ZIP incluye incidentes.csv, eventos.csv e informe.md.</p></div>
              <div className="report-file-list"><span><b>CSV</b> Incidentes</span><span><b>CSV</b> Eventos</span><span><b>MD</b> Informe</span></div>
              {permission.decision === 'allow' && <button className="action-button export-button" onClick={exportReports} disabled={exporting}>{exporting ? 'Preparando ZIP…' : '↓ Descargar reportes'}</button>}
              {permission.decision === 'deny' && <div className="permission-denied">La exportación está bloqueada hasta que se autorice.</div>}
            </article>
            <article className="surface-card agent-card">
              <div className="agent-card-head"><div><div className="eyebrow">AGENT GATE / ACCESS CONTROL</div><h3>Permiso de exportación</h3></div><span className="local-only">LOCAL</span></div>
              <AgentGate
                title="¿Autorizar exportación?"
                description="El módulo de reportes solicita permiso para preparar el paquete de evidencias."
                defaultScope="once"
                folderColor="#ffbf4a"
                showScope={true}
                reversible={true}
                surfaceColor="#191f2b"
                color="#f4f7fb"
                duration={320}
                width="100%"
                radius={18}
                decision={permission.decision}
                onDecision={handlePermission}
              />
              <p className="agent-note">Este control gobierna la descarga desde esta interfaz local; no representa un agente remoto ni sustituye la autenticación del sistema operativo.</p>
            </article>
          </div>
        </section>

        <footer className="app-footer"><span>© SENTINELLOG · LOCAL AUTHENTICATION MONITOR</span><span>Actualización automática del panel · El motor no monitoriza logs en tiempo real.</span></footer>
      </main>

      {detail && <div className="detail-backdrop" role="presentation" onMouseDown={event => { if (event.target === event.currentTarget) setDetail(null); }}>
        <aside className="detail-drawer" role="dialog" aria-modal="true" aria-label={`Detalle incidente ${detail.id}`}>
          <div className="detail-header"><div><div className="eyebrow">INCIDENTE / EVIDENCIA</div><h2>Incidente #{detail.id}</h2></div><button onClick={() => setDetail(null)} aria-label="Cerrar detalle">×</button></div>
          <div className="detail-summary"><span className={`severity-pill ${detail.severidad}`}>{SEVERITY_LABELS[detail.severidad] || detail.severidad}</span><h3>{TYPE_LABELS[detail.tipo] || detail.tipo}</h3><code>{detail.ip}</code><p>{fmt(detail.intentos)} intentos fallidos · {detail.usuarios}</p></div>
          <div className="detail-meta"><div><span>INICIO</span><b>{dateFmt(detail.inicio)}</b></div><div><span>FIN</span><b>{dateFmt(detail.fin)}</b></div><div><span>ESTADO</span><b>{STATUS_LABELS[detail.estado] || detail.estado}</b></div></div>
          <h4>Eventos relacionados</h4>
          <div className="evidence-list">{detail.evidence?.length ? detail.evidence.map((event, index) => <div className="evidence-row" key={`${event.ts}-${index}`}><i className={event.exito ? 'ok' : 'fail'} /> <div><b>{event.exito ? 'Autenticación correcta' : 'Intento fallido'}</b><small>{event.usuario} · {dateFmt(event.ts)}</small></div><span>{event.riesgo || '—'}</span></div>) : <EmptyState>No se encontraron eventos vinculados dentro del período del incidente.</EmptyState>}</div>
          <div className="raw-evidence"><h4>Registro original</h4>{detail.evidence?.slice(0, 5).map((event, index) => <pre key={index}>{event.crudo}</pre>)}</div>
        </aside>
      </div>}
    </div>
  );
}

function fmtValue(value) {
  return typeof value === 'string' && value.endsWith('%') ? value : fmt(value);
}
