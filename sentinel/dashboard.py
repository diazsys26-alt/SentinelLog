import secrets
from datetime import datetime
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from .db import ESTADOS, cambiar_estado, conectar, incidentes
from .reports import CONSEJOS

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4f5f7;color:#1d232b;font:14px/1.45 'Segoe UI',Arial,sans-serif}
header{background:#1f2a37;color:#fff;border-bottom:3px solid #3d6fa5}
header div,main{max-width:1180px;margin:auto;padding:0 24px}
header div{display:flex;justify-content:space-between;align-items:center;height:56px}
h1{font-size:18px;margin:0}header span{color:#b8c4d2;font-size:13px}
main{padding-top:24px;padding-bottom:40px}h2{font-size:15px;margin:32px 0 10px}
.res{display:grid;grid-template-columns:repeat(4,1fr);background:#fff;border:1px solid #dde1e7;border-radius:6px}
.res div{padding:14px 18px;border-left:1px solid #dde1e7;color:#5b6775}.res div:first-child{border:0}
.res b{display:block;font-size:26px;font-weight:600;color:#1d232b}.res .rojo b{color:#a8132f}
nav{display:flex;gap:4px;flex-wrap:wrap;margin:24px 0 10px}
nav a{padding:6px 12px;border-radius:4px;color:#3b4654;text-decoration:none}
nav a:hover{background:#e3e7ec}nav a.sel{background:#1f2a37;color:#fff}
.tabla{overflow-x:auto;background:#fff;border:1px solid #dde1e7;border-radius:6px}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:12px 14px;border-bottom:1px solid #e6e9ed;vertical-align:top}
th{font-size:12px;font-weight:600;color:#5b6775;background:#fafbfc}tr:last-child td{border-bottom:0}
small{display:block;color:#66727f;font-size:12px;margin-top:2px}
.sev{display:inline-block;min-width:64px;text-align:center;padding:2px 8px;border-radius:3px;font-size:12px;font-weight:600}
.critica .sev{background:#a8132f;color:#fff}.alta .sev{background:#fbe3d0;color:#8a3d00}.media .sev{background:#fbf0c4;color:#6b5300}
.ip{font-family:Consolas,monospace}.fecha{white-space:nowrap}
form{display:flex;gap:6px;margin:0}select,button{font:inherit;font-size:13px;padding:5px 8px;border:1px solid #c3cad3;border-radius:4px;background:#fff}
button{cursor:pointer}button:hover{background:#eef1f4}
.vacio{text-align:center;padding:40px;color:#66727f}
.ips{max-width:520px}.barra{height:6px;background:#3d6fa5;border-radius:3px;margin-top:6px}
@media(max-width:640px){.res{grid-template-columns:1fr 1fr}.res div{border:0}}
"""

NOMBRES = {"abierto": "Abierto", "investigando": "Investigando", "resuelto": "Resuelto",
           "falso_positivo": "Falso positivo", "fuerza_bruta": "Fuerza bruta",
           "rociado_contrasenas": "Rociado de contraseñas", "acceso_comprometido": "Acceso comprometido",
           "critica": "Crítica", "alta": "Alta", "media": "Media"}

def _fecha(t):
    return datetime.fromisoformat(t).strftime("%d/%m/%Y %H:%M:%S")

def pagina(c, token, estado=None):
    uno = lambda sql: c.execute(sql).fetchone()[0]
    criticos = uno("SELECT COUNT(*) FROM incidentes WHERE severidad='critica' AND estado IN ('abierto','investigando')")
    datos = [("Eventos registrados", uno("SELECT COUNT(*) FROM eventos"), ""),
             ("Accesos fallidos", uno("SELECT COUNT(*) FROM eventos WHERE exito=0"), ""),
             ("Incidentes abiertos", uno("SELECT COUNT(*) FROM incidentes WHERE estado='abierto'"), ""),
             ("Críticos sin cerrar", criticos, "rojo" if criticos else "")]
    resumen = "".join(f"<div class='{cl}'><b>{v}</b>{k}</div>" for k,v,cl in datos)

    filtros = f"<a href='/' class='{'' if estado else 'sel'}'>Todos</a>"
    for e in ESTADOS:
        filtros += f"<a href='/?estado={e}' class='{'sel' if e==estado else ''}'>{NOMBRES[e]}</a>"

    filas = ""
    for r in incidentes(c, estado):
        ops = "".join(f"<option value={e}{' selected' if e == r['estado'] else ''}>{NOMBRES[e]}</option>" for e in ESTADOS)
        filas += (f"<tr class='{r['severidad']}'><td><span class=sev>{NOMBRES[r['severidad']]}</span></td>"
                  f"<td><b>{NOMBRES[r['tipo']]}</b><small>{CONSEJOS[r['tipo']]}</small></td>"
                  f"<td><span class=ip>{escape(r['ip'])}</span><small>{r['intentos']} intentos · {escape(r['usuarios'])}</small></td>"
                  f"<td class=fecha>{_fecha(r['inicio'])}<small>hasta {_fecha(r['fin'])}</small></td>"
                  f"<td><form method=post action=/estado><input type=hidden name=token value={token}>"
                  f"<input type=hidden name=id value={r['id']}><select name=estado aria-label='Estado'>{ops}</select>"
                  "<button>Guardar</button></form></td></tr>")
    if not filas:
        msg = "No hay incidentes con este estado." if estado else "Todavía no hay incidentes. Carga un CSV o un registro SSH de Linux con: python main.py analizar archivo"
        filas = f"<tr><td colspan=5 class=vacio>{msg}</td></tr>"

    ips = c.execute("SELECT ip, COUNT(*) n FROM eventos WHERE exito=0 GROUP BY ip ORDER BY n DESC LIMIT 5").fetchall()
    top = "".join(f"<tr><td class=ip>{escape(r['ip'])}<div class=barra style='width:{r['n']*100//ips[0]['n']}%'></div></td>"
                  f"<td>{r['n']}</td></tr>" for r in ips) or "<tr><td colspan=2 class=vacio>Sin datos</td></tr>"

    return ("<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>SentinelLog</title><style>{CSS}</style>"
            "<header><div><h1>SentinelLog</h1><span>Monitoreo de accesos</span></div></header><main>"
            f"<section class=res>{resumen}</section><nav>{filtros}</nav>"
            "<div class=tabla><table><tr><th>Severidad<th>Incidente<th>Origen<th>Periodo<th>Estado</tr>"
            f"{filas}</table></div><h2>IP con más fallos</h2>"
            f"<div class='tabla ips'><table><tr><th>Dirección IP<th>Fallos</tr>{top}</table></div></main>")

def servir(ruta_db, puerto=8000):
    token = secrets.token_hex(16)
    validos = {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}

    class Panel(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if self.headers.get("Host") not in validos or url.path != "/":
                return self.send_error(404)
            estado = parse_qs(url.query).get("estado", [None])[0]
            c = conectar(ruta_db)
            cuerpo = pagina(c, token, estado).encode()
            c.close()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def do_POST(self):
            try:
                largo = min(int(self.headers.get("Content-Length", 0)), 2048)
                d = {k: v[0] for k, v in parse_qs(self.rfile.read(largo).decode()).items()}
                if self.headers.get("Host") not in validos or not secrets.compare_digest(d["token"], token):
                    return self.send_error(403)
                c = conectar(ruta_db)
                cambiar_estado(c, int(d["id"]), d["estado"])
                c.close()
            except (KeyError, ValueError, TypeError):
                return self.send_error(400)
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

    print(f"Panel en http://127.0.0.1:{puerto}  (Ctrl+C para salir)")
    try:
        HTTPServer(("127.0.0.1", puerto), Panel).serve_forever()
    except KeyboardInterrupt:
        pass
