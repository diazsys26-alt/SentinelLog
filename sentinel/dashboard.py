"""Panel local de incidentes (solo 127.0.0.1)."""
import secrets
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from .db import ESTADOS, cambiar_estado, conectar, incidentes
from .reports import CONSEJOS

CSS = """
body{margin:0;background:#e9eef2;color:#14263d;font:15px/1.5 'Segoe UI',system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:24px}h1{margin:0;font-size:30px}
.res{display:flex;gap:32px;flex-wrap:wrap;margin:16px 0}.res b{display:block;font-size:28px}
nav a{margin-right:14px;color:#14263d}.tabla{overflow-x:auto}
table{width:100%;border-collapse:collapse;background:#fff;margin:12px 0 28px}
th,td{text-align:left;padding:10px;border-bottom:1px solid #d5dde5;vertical-align:top}
td:first-child{border-left:8px solid #8494a6}
.critica td:first-child{border-color:#b4123c}.alta td:first-child{border-color:#e06a00}
.media td:first-child{border-color:#d9a900}small{color:#506278;display:block}
"""

def pagina(c, token, estado=None):
    uno = lambda sql: c.execute(sql).fetchone()[0]
    datos = [("Eventos", uno("SELECT COUNT(*) FROM eventos")),
             ("Accesos fallidos", uno("SELECT COUNT(*) FROM eventos WHERE exito=0")),
             ("Incidentes abiertos", uno("SELECT COUNT(*) FROM incidentes WHERE estado='abierto'")),
             ("Críticos sin cerrar", uno("SELECT COUNT(*) FROM incidentes WHERE severidad='critica' "
                                         "AND estado IN ('abierto','investigando')"))]
    filas = ""
    for r in incidentes(c, estado):
        ops = "".join(f"<option{' selected' if e == r['estado'] else ''}>{e}</option>" for e in ESTADOS)
        filas += (f"<tr class='{r['severidad']}'><td>#{r['id']} {r['severidad']}</td>"
                  f"<td>{r['tipo'].replace('_', ' ')}<small>{CONSEJOS[r['tipo']]}</small></td>"
                  f"<td>{escape(r['ip'])}<small>{r['intentos']} fallos: {escape(r['usuarios'])}</small></td>"
                  f"<td>{r['inicio'].replace('T', ' ')}<small>hasta {r['fin'].replace('T', ' ')}</small></td>"
                  f"<td><form method=post action=/estado><input type=hidden name=token value={token}>"
                  f"<input type=hidden name=id value={r['id']}><select name=estado>{ops}</select> "
                  "<button>Guardar</button></form></td></tr>")
    top = "".join(f"<tr><td>{escape(r['ip'])}</td><td>{r['n']}</td></tr>" for r in c.execute(
        "SELECT ip, COUNT(*) n FROM eventos WHERE exito=0 GROUP BY ip ORDER BY n DESC LIMIT 5"))
    filtros = "<a href='/'>Todos</a>" + "".join(f"<a href='/?estado={e}'>{e}</a>" for e in ESTADOS)
    resumen = "".join(f"<div><b>{v}</b>{k}</div>" for k, v in datos)
    return (f"<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<title>SentinelLog</title><style>{CSS}</style><main><h1>SentinelLog</h1>"
            f"<div class=res>{resumen}</div><nav>{filtros}</nav><div class=tabla><table>"
            "<tr><th>Severidad<th>Incidente<th>Origen<th>Periodo<th>Estado</tr>"
            f"{filas or '<tr><td colspan=5>No hay incidentes. Analiza un registro con main.py analizar.</td></tr>'}"
            f"</table></div><h2>IP con más fallos</h2><table><tr><th>IP<th>Fallos</tr>{top}</table></main>")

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
