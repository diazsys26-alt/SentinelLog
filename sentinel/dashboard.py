import secrets
from datetime import datetime
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from .db import ESTADOS, cambiar_estado, conectar
from .reports import CONSEJOS, exportar

NOMBRES = {
    "abierto":"Abierto", "investigando":"Investigando", "resuelto":"Resuelto",
    "falso_positivo":"Falso positivo", "fuerza_bruta":"Fuerza bruta",
    "rociado_contrasenas":"Password spraying", "acceso_comprometido":"Acceso comprometido",
    "critica":"Crítica", "alta":"Alta", "media":"Media"
}
PALETTE = {"critica":"#fb5268", "alta":"#f5a34d", "media":"#e9c45c"}
CSS = r'''
:root{color-scheme:dark;--bg:#080d18;--panel:#101a2b;--line:#22324b;--muted:#8292ad;--text:#e8eef9;--cyan:#4bd5e8;--blue:#638cff;--green:#42d6a4;--red:#fb5268;--amber:#f5a34d}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 15% -15%,#173052 0,transparent 42%),var(--bg);color:var(--text);font:14px/1.5 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:inherit;text-decoration:none}button,input,select{font:inherit}.shell{max-width:1440px;margin:auto;padding:26px 34px 48px}
.topbar{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:28px}.brand{display:flex;align-items:center;gap:13px}.logo{width:44px;height:44px;border:1px solid #31516d;border-radius:13px;display:grid;place-items:center;background:linear-gradient(145deg,#183c55,#12243a);color:var(--cyan);font-size:22px}
.brand h1{font-size:19px;letter-spacing:.12em;margin:0;font-weight:800}.brand p{margin:2px 0 0;color:var(--muted);font-size:12px;letter-spacing:.04em}.top-actions{display:flex;align-items:center;gap:10px}
.live{display:flex;align-items:center;gap:8px;color:#9db0c9;font-size:12px;padding:8px 12px;border:1px solid var(--line);border-radius:30px;background:#101a2b}.dot{width:7px;height:7px;background:var(--green);border-radius:50%;box-shadow:0 0 12px #42d6a4}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:9px 13px;border:1px solid #2b4260;background:#17263c;color:#dce8f7;border-radius:9px;font-weight:650;cursor:pointer}.btn:hover{border-color:var(--cyan);background:#1b304b}.btn.primary{background:#1d5267;border-color:#27778b;color:#e6fbff}
.eyebrow{font-size:11px;color:var(--cyan);letter-spacing:.16em;text-transform:uppercase;font-weight:800;margin-bottom:7px}.heading{display:flex;justify-content:space-between;align-items:end;gap:20px;margin-bottom:18px}.heading h2{font-size:25px;letter-spacing:-.04em;margin:0}.heading p{margin:5px 0 0;color:var(--muted)}
.grid{display:grid;gap:15px}.metrics{grid-template-columns:repeat(4,minmax(0,1fr));margin-bottom:17px}.metric,.panel{background:linear-gradient(145deg,#121e31,#0e1727);border:1px solid var(--line);border-radius:14px;box-shadow:0 12px 35px #0002}
.metric{padding:18px 19px;position:relative;overflow:hidden}.metric:after{content:"";position:absolute;width:90px;height:90px;right:-35px;top:-38px;border-radius:50%;background:var(--glow,#4bd5e8);opacity:.08}.metric-label{color:#9aabc4;font-size:12px;font-weight:650}.metric-value{font-size:30px;font-weight:800;letter-spacing:-.05em;margin:7px 0 1px;font-variant-numeric:tabular-nums}.metric-foot{font-size:11px;color:var(--muted)}.metric-icon{float:right;font-size:18px;color:var(--glow,var(--cyan));border:1px solid #ffffff12;border-radius:9px;width:34px;height:34px;display:grid;place-items:center}
.analytics{grid-template-columns:1.65fr 1fr;margin-bottom:17px}.panel{padding:19px;min-width:0}.panel-head{display:flex;align-items:start;justify-content:space-between;gap:14px;margin-bottom:15px}.panel-title{font-size:14px;font-weight:750;margin:0}.panel-sub{font-size:11px;color:var(--muted);margin-top:3px}.legend{display:flex;gap:12px;flex-wrap:wrap;color:#9aabc4;font-size:11px}
.chart{width:100%;height:auto;display:block;overflow:visible}.chart text{fill:#8292ad;font-size:10px}.chart .gridline{stroke:#263750;stroke-width:1;stroke-dasharray:3 5}.chart .line{fill:none;stroke:var(--cyan);stroke-width:2.8;stroke-linecap:round;stroke-linejoin:round}.chart .area{fill:url(#areaFill)}.chart .point{fill:#0d1929;stroke:var(--cyan);stroke-width:2}
.severity-list{display:grid;gap:15px;padding-top:3px}.sev-row{display:grid;grid-template-columns:78px 1fr 30px;gap:10px;align-items:center;font-size:12px}.sev-name{color:#b4c1d5}.track{height:8px;background:#202e44;border-radius:20px;overflow:hidden}.fill{height:100%;border-radius:20px}.sev-count{text-align:right;font-variant-numeric:tabular-nums;color:#e4ecf8;font-weight:700}
.lower{grid-template-columns:1.2fr .8fr;margin-bottom:17px}.ip-list{display:grid;gap:13px}.ip-row{display:grid;grid-template-columns:minmax(0,1fr) 1.3fr 38px;gap:12px;align-items:center}.ip-name{font:12px ui-monospace,Consolas,monospace;color:#d4e0f1;overflow-wrap:anywhere}.ip-track{height:6px;background:#202e44;border-radius:10px;overflow:hidden}.ip-fill{height:100%;background:linear-gradient(90deg,#4279df,#4bd5e8);border-radius:10px}.ip-num{text-align:right;color:#aebdd1;font-size:12px;font-weight:700}
.activity{display:grid}.activity-row{display:grid;grid-template-columns:10px minmax(0,1fr) auto;gap:10px;align-items:start;padding:10px 0;border-bottom:1px solid #1e2b40}.activity-row:last-child{border:0}.activity-dot{width:7px;height:7px;margin-top:6px;border-radius:50%;background:var(--tone,var(--cyan));box-shadow:0 0 9px var(--tone,var(--cyan))}.activity-main{font-size:12px;color:#dce6f4}.activity-meta{font-size:10px;color:var(--muted);margin-top:3px}.activity-time{font-size:10px;color:#8192aa;white-space:nowrap}
.incidents{margin-top:17px}.toolbar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:14px 0}.filters{display:flex;gap:6px;flex-wrap:wrap}.filter{padding:7px 11px;border:1px solid var(--line);border-radius:8px;color:#9aabc4;font-size:11px;font-weight:650}.filter:hover,.filter.active{background:#1b3550;border-color:#3b6a89;color:#e7f8ff}
.search-form{display:flex;gap:7px}.search-form input{width:210px;max-width:50vw;background:#0b1423;border:1px solid var(--line);border-radius:8px;padding:8px 10px;color:var(--text);outline:none}.search-form input:focus{border-color:var(--cyan)}
.table-wrap{overflow:auto;border:1px solid var(--line);border-radius:11px}table{border-collapse:collapse;width:100%;min-width:850px}th{text-align:left;background:#111d30;color:#8193ad;font-size:10px;text-transform:uppercase;letter-spacing:.1em;padding:12px 14px}td{padding:13px 14px;border-top:1px solid #1e2b40;vertical-align:middle;font-size:12px}tbody tr:hover{background:#152238}
.pill{display:inline-flex;padding:4px 8px;border-radius:6px;font-size:10px;font-weight:800;letter-spacing:.04em}.pill.critica{background:#5a2433;color:#ff9eaa}.pill.alta{background:#50351f;color:#ffc17e}.pill.media{background:#4a421e;color:#f4dc82}.type{font-weight:700;color:#e0eafa}.muted{color:var(--muted);font-size:10px;margin-top:3px}.ip-cell{font:12px ui-monospace,Consolas,monospace;color:#b9d8ed}.status-form{display:flex;gap:6px}.status-form select{min-width:125px;background:#0b1423;border:1px solid #30415b;color:#dce6f4;border-radius:7px;padding:6px}.status-form button{background:#1a3951;border:1px solid #315c79;color:#dff8ff;border-radius:7px;padding:6px 9px;cursor:pointer}.empty{text-align:center;color:var(--muted);padding:36px}
.footer{display:flex;justify-content:space-between;gap:12px;color:#657792;font-size:10px;margin-top:22px}
@media(max-width:950px){.metrics{grid-template-columns:repeat(2,1fr)}.analytics,.lower{grid-template-columns:1fr}}
@media(max-width:600px){.shell{padding:18px 14px 32px}.topbar{align-items:flex-start}.top-actions{flex-direction:column;align-items:flex-end}.live{display:none}.heading{align-items:flex-start;flex-direction:column}.heading h2{font-size:22px}.metric{padding:14px}.metric-value{font-size:25px}.panel{padding:15px}.metrics{gap:9px}.metric-label{font-size:11px}.footer{flex-direction:column}}
'''

def _fecha(value):
    try:
        return datetime.fromisoformat(value).strftime("%d %b %Y · %H:%M")
    except (TypeError, ValueError):
        return "—"

def _count(c, sql):
    return c.execute(sql).fetchone()[0]

def _timeline(c):
    rows = list(reversed(c.execute("SELECT substr(ts,1,10) dia, SUM(CASE WHEN exito=0 THEN 1 ELSE 0 END) fallos FROM eventos GROUP BY dia ORDER BY dia DESC LIMIT 7").fetchall()))
    if not rows:
        return '<div class="empty">Aún no hay eventos para construir la línea temporal.</div>'
    labels = [datetime.strptime(r["dia"], "%Y-%m-%d").strftime("%d %b") for r in rows]
    values = [r["fallos"] or 0 for r in rows]
    w,h,left,right,top,bottom = 680,210,42,12,18,34
    maximum = max(values + [1])
    xs = [left+i*(w-left-right)/max(1,len(values)-1) for i in range(len(values))]
    ys = [top+(h-top-bottom)*(1-v/maximum) for v in values]
    points = " ".join(f"{x:.1f},{y:.1f}" for x,y in zip(xs,ys))
    area = f"{xs[0]:.1f},{h-bottom} "+points+f" {xs[-1]:.1f},{h-bottom}"
    grid = ""
    for i in range(4):
        y = top+i*(h-top-bottom)/3
        grid += f'<line class="gridline" x1="{left}" y1="{y:.1f}" x2="{w-right}" y2="{y:.1f}"/><text x="4" y="{y+4:.1f}">{round(maximum*(1-i/3))}</text>'
    ticks = "".join(f'<text x="{x:.1f}" y="{h-8}" text-anchor="middle">{escape(label)}</text>' for x,label in zip(xs,labels))
    dots = "".join(f'<circle class="point" cx="{x:.1f}" cy="{y:.1f}" r="4"><title>{escape(label)}: {value} fallos</title></circle>' for x,y,label,value in zip(xs,ys,labels,values))
    return f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="Intentos fallidos por día"><defs><linearGradient id="areaFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#4bd5e8" stop-opacity=".28"/><stop offset="1" stop-color="#4bd5e8" stop-opacity="0"/></linearGradient></defs>{grid}<polygon class="area" points="{area}"/><polyline class="line" points="{points}"/>{dots}{ticks}</svg>'

def _severity(c):
    counts = {r["severidad"]:r["n"] for r in c.execute("SELECT severidad,COUNT(*) n FROM incidentes GROUP BY severidad")}
    total = sum(counts.values())
    if not total:
        return '<div class="empty">Sin incidentes detectados todavía.</div>'
    rows = ""
    for key,label in (("critica","Crítica"),("alta","Alta"),("media","Media")):
        n = counts.get(key,0); pct = round(n*100/total)
        rows += f'<div class="sev-row"><span class="sev-name">{label}</span><div class="track"><div class="fill" style="width:{pct}%;background:{PALETTE[key]}"></div></div><b class="sev-count">{n}</b></div>'
    return f'<div class="severity-list">{rows}<div class="muted">{total} incidentes · porcentajes sobre incidentes registrados</div></div>'

def _top_ips(c):
    rows = c.execute("SELECT ip,COUNT(*) n FROM eventos WHERE exito=0 GROUP BY ip ORDER BY n DESC LIMIT 6").fetchall()
    if not rows:
        return '<div class="empty">No hay intentos fallidos registrados.</div>'
    maximum = max(r["n"] for r in rows)
    items = ''.join(f'<div class="ip-row"><span class="ip-name">{escape(r["ip"])}</span><div class="ip-track"><div class="ip-fill" style="width:{r["n"]*100/maximum:.1f}%"></div></div><b class="ip-num">{r["n"]}</b></div>' for r in rows)
    return f'<div class="ip-list">{items}</div>'

def _activity(c):
    rows = c.execute("SELECT tipo,ip,severidad,estado,fin,intentos FROM incidentes ORDER BY fin DESC,id DESC LIMIT 5").fetchall()
    if not rows:
        return '<div class="empty">La actividad aparecerá aquí cuando se detecten incidentes.</div>'
    items = []
    for r in rows:
        tone = PALETTE.get(r["severidad"], "#4bd5e8")
        items.append(f'<div class="activity-row"><i class="activity-dot" style="--tone:{tone}"></i><div><div class="activity-main">{escape(NOMBRES.get(r["tipo"],r["tipo"]))} · <span class="ip-cell">{escape(r["ip"])}</span></div><div class="activity-meta">{r["intentos"]} intentos · {escape(NOMBRES.get(r["estado"],r["estado"]))}</div></div><time class="activity-time">{escape(_fecha(r["fin"]))}</time></div>')
    return '<div class="activity">'+''.join(items)+'</div>'

def pagina(c, token, estado=None, severidad=None, q=""):
    total = _count(c, "SELECT COUNT(*) FROM eventos")
    fallos = _count(c, "SELECT COUNT(*) FROM eventos WHERE exito=0")
    exitos = _count(c, "SELECT COUNT(*) FROM eventos WHERE exito=1")
    activos = _count(c, "SELECT COUNT(*) FROM incidentes WHERE estado IN ('abierto','investigando')")
    criticos = _count(c, "SELECT COUNT(*) FROM incidentes WHERE severidad='critica' AND estado IN ('abierto','investigando')")
    ips = _count(c, "SELECT COUNT(DISTINCT ip) FROM eventos")
    tasa = fallos*100/total if total else 0
    metrics = [
        ("Eventos analizados",total,"◈","var(--cyan)",f"{exitos} accesos correctos"),
        ("Intentos fallidos",fallos,"⌁","var(--amber)",f"{tasa:.1f}% del total registrado"),
        ("Incidentes activos",activos,"⚑","var(--blue)",f"{criticos} críticos sin cerrar"),
        ("IPs observadas",ips,"◎","var(--green)","Orígenes únicos en los registros")
    ]
    cards = ''.join(f'<article class="metric" style="--glow:{tone}"><span class="metric-icon">{ico}</span><div class="metric-label">{label}</div><div class="metric-value">{value:,}</div><div class="metric-foot">{foot}</div></article>' for label,value,ico,tone,foot in metrics)

    conditions=[]; args=[]
    if estado in ESTADOS:
        conditions.append("estado=?"); args.append(estado)
    if severidad in ("critica","alta","media"):
        conditions.append("severidad=?"); args.append(severidad)
    if q:
        conditions.append("(ip LIKE ? OR tipo LIKE ? OR usuarios LIKE ?)"); args.extend([f"%{q}%"]*3)
    sql = "SELECT * FROM incidentes"+(" WHERE "+" AND ".join(conditions) if conditions else "")+" ORDER BY CASE severidad WHEN 'critica' THEN 0 WHEN 'alta' THEN 1 ELSE 2 END, fin DESC"
    rows = c.execute(sql,args).fetchall()
    filters = '<a class="filter '+("active" if not estado else "")+'" href="/">Todos</a>'
    for value in ESTADOS:
        filters += f'<a class="filter {"active" if estado==value else ""}" href="/?estado={value}">{NOMBRES[value]}</a>'
    sev_options = ''.join(f'<option value="{s}" {"selected" if severidad==s else ""}>{NOMBRES[s]}</option>' for s in ("critica","alta","media"))
    table_rows=[]
    for r in rows:
        options=''.join(f'<option value="{e}" {"selected" if e==r["estado"] else ""}>{NOMBRES[e]}</option>' for e in ESTADOS)
        table_rows.append(f'<tr><td><span class="pill {escape(r["severidad"])}">{NOMBRES.get(r["severidad"],r["severidad"])}</span></td><td><div class="type">{NOMBRES.get(r["tipo"],escape(r["tipo"]))}</div><div class="muted">{escape(CONSEJOS.get(r["tipo"],"Revisar el evento"))}</div></td><td><div class="ip-cell">{escape(r["ip"])}</div><div class="muted">{r["intentos"]} intentos · {escape(r["usuarios"])}</div></td><td>{escape(_fecha(r["inicio"]))}<div class="muted">hasta {escape(_fecha(r["fin"]))}</div></td><td><form class="status-form" method="post" action="/estado"><input type="hidden" name="token" value="{token}"><input type="hidden" name="id" value="{r["id"]}"><select name="estado" aria-label="Estado del incidente">{options}</select><button type="submit" title="Guardar estado">↵</button></form></td></tr>')
    if not table_rows:
        table_rows=['<tr><td colspan="5" class="empty">No hay incidentes que coincidan con estos filtros.</td></tr>']
    q = escape(q, quote=True)
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SentinelLog · Security Operations</title><meta name="theme-color" content="#080d18"><style>{CSS}</style></head><body><div class="shell">
<header class="topbar"><div class="brand"><div class="logo">⌁</div><div><h1>SENTINELLOG</h1><p>AUTHENTICATION THREAT INTELLIGENCE</p></div></div><div class="top-actions"><span class="live"><i class="dot"></i> MOTOR DE ANÁLISIS LOCAL</span><a class="btn" href="/reporte">↓ Exportar reportes</a><a class="btn primary" href="/">↻ Actualizar</a></div></header>
<section class="heading"><div><div class="eyebrow">CENTRO DE OPERACIONES · OVERVIEW</div><h2>Panel de seguridad</h2><p>Visibilidad de autenticaciones, patrones sospechosos e incidentes detectados.</p></div></section>
<section class="grid metrics">{cards}</section>
<section class="grid analytics"><article class="panel"><div class="panel-head"><div><h3 class="panel-title">Actividad de autenticación</h3><div class="panel-sub">Intentos fallidos por día · últimos 7 días con datos</div></div></div>{_timeline(c)}</article><article class="panel"><div class="panel-head"><div><h3 class="panel-title">Incidentes por severidad</h3><div class="panel-sub">Distribución de alertas detectadas</div></div></div>{_severity(c)}</article></section>
<section class="grid lower"><article class="panel"><div class="panel-head"><div><h3 class="panel-title">Orígenes con más fallos</h3><div class="panel-sub">Direcciones IP ordenadas por intentos fallidos</div></div></div>{_top_ips(c)}</article><article class="panel"><div class="panel-head"><div><h3 class="panel-title">Actividad reciente</h3><div class="panel-sub">Últimos incidentes registrados</div></div></div>{_activity(c)}</article></section>
<section class="panel incidents"><div class="panel-head"><div><h3 class="panel-title">Gestión de incidentes</h3><div class="panel-sub">{len(rows)} resultados · cambia el estado para actualizar el seguimiento</div></div><span class="live">SQLite · Persistente</span></div>
<div class="toolbar"><div class="filters">{filters}</div><form class="search-form" method="get" action="/"><input name="q" value="{q}" placeholder="Buscar IP, tipo o usuario…"><select name="severidad" aria-label="Filtrar severidad"><option value="">Todas las severidades</option>{sev_options}</select><button class="btn" type="submit">Filtrar</button></form></div>
<div class="table-wrap"><table><thead><tr><th>Severidad</th><th>Detección</th><th>Origen / evidencia</th><th>Periodo</th><th>Seguimiento</th></tr></thead><tbody>{''.join(table_rows)}</tbody></table></div></section>
<footer class="footer"><span>SENTINELLOG · LOCAL AUTHENTICATION MONITOR</span><span>Datos de SQLite. El sistema analiza archivos; no monitorea en tiempo real.</span></footer></div></body></html>'''

def servir(ruta_db, puerto=8000):
    token=secrets.token_hex(16)
    validos={f"127.0.0.1:{puerto}",f"localhost:{puerto}"}
    class Panel(BaseHTTPRequestHandler):
        def _host_ok(self):
            return self.headers.get("Host") in validos
        def do_GET(self):
            url=urlparse(self.path); params=parse_qs(url.query)
            if not self._host_ok():
                return self.send_error(404)
            if url.path=="/reporte":
                c=conectar(ruta_db)
                try: exportar(c)
                finally: c.close()
                self.send_response(303); self.send_header("Location","/"); self.end_headers(); return
            if url.path!="/":
                return self.send_error(404)
            c=conectar(ruta_db)
            try:
                body=pagina(c,token,params.get("estado",[None])[0],params.get("severidad",[None])[0],params.get("q",[""])[0][:80]).encode("utf-8")
            finally: c.close()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(body)
        def do_POST(self):
            try:
                if not self._host_ok(): return self.send_error(404)
                length=min(int(self.headers.get("Content-Length",0)),2048)
                data={k:v[0] for k,v in parse_qs(self.rfile.read(length).decode()).items()}
                if not secrets.compare_digest(data["token"],token): return self.send_error(403)
                c=conectar(ruta_db)
                try: cambiar_estado(c,int(data["id"]),data["estado"])
                finally: c.close()
            except (KeyError,ValueError,TypeError): return self.send_error(400)
            self.send_response(303); self.send_header("Location","/"); self.end_headers()
        def log_message(self, fmt, *args): pass
    print(f"Panel en http://127.0.0.1:{puerto}  (Ctrl+C para salir)")
    try: HTTPServer(("127.0.0.1",puerto),Panel).serve_forever()
    except KeyboardInterrupt: pass
