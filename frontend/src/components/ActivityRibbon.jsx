import { useEffect, useMemo, useState } from 'react';
import './ActivityRibbon.css';

/** Interactive, keyboard-accessible adaptation of React Bits ActivityRibbon.
 *  It uses the real hourly buckets returned by SentinelLog's local API.
 */
export default function ActivityRibbon({ label = 'Actividad', unit = 'eventos', data = [], onIndexChange }) {
  const [activeIndex, setActiveIndex] = useState(Math.max(0, data.length - 1));
  useEffect(() => {
    setActiveIndex(Math.max(0, data.length - 1));
  }, [data.length]);
  const safeData = data.length ? data : [{ label: '—', value: 0 }];
  const max = Math.max(1, ...safeData.map(point => Number(point.value) || 0));
  const width = 760;
  const height = 220;
  const pad = { left: 16, right: 16, top: 20, bottom: 36 };
  const points = useMemo(() => safeData.map((point, index) => ({
    x: pad.left + (index / Math.max(1, safeData.length - 1)) * (width - pad.left - pad.right),
    y: pad.top + (1 - (Number(point.value) || 0) / max) * (height - pad.top - pad.bottom),
  })), [safeData, max]);
  const line = points.map((point, index) => `${index ? 'L' : 'M'} ${point.x} ${point.y}`).join(' ');
  const area = `${line} L ${points.at(-1)?.x ?? pad.left} ${height - pad.bottom} L ${points[0]?.x ?? pad.left} ${height - pad.bottom} Z`;
  const current = safeData[Math.min(activeIndex, safeData.length - 1)] ?? safeData[0];
  const previous = safeData[Math.max(0, Math.min(activeIndex, safeData.length - 1) - 1)] ?? current;
  const change = (Number(current.value) || 0) - (Number(previous.value) || 0);

  const choose = index => {
    const next = Math.max(0, Math.min(safeData.length - 1, index));
    setActiveIndex(next);
    onIndexChange?.(next, safeData[next]);
  };
  const onPointer = event => {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    choose(Math.round(x * (safeData.length - 1)));
  };

  return (
    <section className="activity-ribbon" aria-label={label}>
      <div className="ribbon-reading">
        <div>
          <span className="ribbon-kicker">{label}</span>
          <div className="ribbon-value">{Number(current.value || 0).toLocaleString('es-PE')} <small>{unit}</small></div>
        </div>
        <div className={`ribbon-delta ${change > 0 ? 'is-up' : change < 0 ? 'is-down' : ''}`}>
          {activeIndex === 0 ? 'Punto inicial' : `${change > 0 ? '+' : ''}${change.toLocaleString('es-PE')} vs. punto anterior`}
        </div>
      </div>
      <svg className="ribbon-chart" viewBox={`0 0 ${width} ${height}`} role="slider" aria-label="Explorar actividad por hora"
        aria-valuemin={0} aria-valuemax={safeData.length - 1} aria-valuenow={activeIndex} tabIndex={0}
        onPointerMove={onPointer}
        onPointerDown={onPointer} onKeyDown={event => {
          if (event.key === 'ArrowRight') { event.preventDefault(); choose(activeIndex + 1); }
          if (event.key === 'ArrowLeft') { event.preventDefault(); choose(activeIndex - 1); }
          if (event.key === 'Home') { event.preventDefault(); choose(0); }
          if (event.key === 'End') { event.preventDefault(); choose(safeData.length - 1); }
        }}>
        <defs>
          <linearGradient id="ribbon-area" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#58d9e8" stopOpacity=".28" />
            <stop offset="100%" stopColor="#58d9e8" stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0.25, 0.5, 0.75, 1].map(ratio => <line key={ratio} x1={pad.left} x2={width - pad.right} y1={pad.top + (height - pad.top - pad.bottom) * ratio} y2={pad.top + (height - pad.top - pad.bottom) * ratio} className="ribbon-grid" />)}
        <path d={area} fill="url(#ribbon-area)" />
        <path d={line} className="ribbon-line" />
        {points.map((point, index) => <circle key={index} cx={point.x} cy={point.y} r={index === activeIndex ? 6 : 2.6} className={index === activeIndex ? 'ribbon-point active' : 'ribbon-point'} />)}
        <line x1={points[activeIndex]?.x ?? pad.left} x2={points[activeIndex]?.x ?? pad.left} y1={pad.top} y2={height - pad.bottom} className="ribbon-cursor" />
        {points.map((point, index) => index % 2 === 0 || index === points.length - 1 ? <text key={index} x={point.x} y={height - 10} textAnchor="middle" className="ribbon-label">{safeData[index].label}</text> : null)}
      </svg>
      <div className="ribbon-help">Arrastra sobre la gráfica o usa ← → para explorar los valores.</div>
    </section>
  );
}
