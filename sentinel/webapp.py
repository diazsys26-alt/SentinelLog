"""API local y servidor de la interfaz React de SentinelLog."""
from __future__ import annotations

import json
import mimetypes
import secrets
import tempfile
import zipfile
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .db import ESTADOS, cambiar_estado, conectar
from .reports import exportar

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"      # interfaz React compilada (npm run build)
FALLBACK = ROOT / "fallback"  # panel ligero de respaldo, versionado en Git
SEVERIDADES = ("critica", "alta", "media")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def _etiqueta_dia(fecha):
    """Etiqueta corta en español (independiente del idioma del sistema)."""
    return f"{fecha.day:02d} {MESES[fecha.month - 1]}"


def _dict_rows(rows):
    return [dict(row) for row in rows]


def _count(conn, sql, params=()):
    row = conn.execute(sql, params).fetchone()
    return int(row[0] or 0)


def _latest_datetime(conn):
    row = conn.execute("SELECT MAX(ts) FROM eventos").fetchone()
    value = row[0] if row else None
    if not value:
        return datetime.now().replace(minute=0, second=0, microsecond=0)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except (TypeError, ValueError):
        return datetime.now().replace(minute=0, second=0, microsecond=0)


def _overview(conn, period="7d"):
    total = _count(conn, "SELECT COUNT(*) FROM eventos")
    failed = _count(conn, "SELECT COUNT(*) FROM eventos WHERE exito=0")
    success = _count(conn, "SELECT COUNT(*) FROM eventos WHERE exito=1")
    active = _count(conn, "SELECT COUNT(*) FROM incidentes WHERE estado IN ('abierto','investigando')")
    critical = _count(conn, "SELECT COUNT(*) FROM incidentes WHERE severidad='critica' AND estado IN ('abierto','investigando')")
    ip_count = _count(conn, "SELECT COUNT(DISTINCT ip) FROM eventos")

    latest = _latest_datetime(conn)
    daily_rows = conn.execute(
        "SELECT substr(ts,1,10) AS day, COUNT(*) AS total, "
        "SUM(CASE WHEN exito=0 THEN 1 ELSE 0 END) AS failed, "
        "SUM(CASE WHEN exito=1 THEN 1 ELSE 0 END) AS success "
        "FROM eventos GROUP BY substr(ts,1,10) ORDER BY day"
    ).fetchall()
    daily_map = {row["day"]: dict(row) for row in daily_rows}
    days = 30 if period == "30d" else 7
    daily = []
    for offset in range(days - 1, -1, -1):
        day = (latest.date() - timedelta(days=offset)).isoformat()
        values = daily_map.get(day, {})
        daily.append({
            "label": _etiqueta_dia(datetime.fromisoformat(day)),
            "date": day,
            "events": int(values.get("total", 0) or 0),
            "failed": int(values.get("failed", 0) or 0),
            "success": int(values.get("success", 0) or 0),
        })

    # La banda horaria parte del evento más reciente para que el gráfico siempre
    # refleje el último archivo importado, incluso si no se analizó hoy.
    hour_end = latest.replace(minute=0, second=0, microsecond=0)
    hour_start = hour_end - timedelta(hours=11)
    hour_rows = conn.execute(
        "SELECT replace(substr(ts,1,13),' ','T') AS hour_key, "
        "SUM(CASE WHEN exito=0 THEN 1 ELSE 0 END) AS failed, COUNT(*) AS events "
        "FROM eventos GROUP BY replace(substr(ts,1,13),' ','T')"
    ).fetchall()
    hour_map = {row["hour_key"]: row for row in hour_rows}
    hourly = []
    for offset in range(12):
        point = hour_start + timedelta(hours=offset)
        key = point.strftime("%Y-%m-%dT%H")
        row = hour_map.get(key)
        hourly.append({
            "label": point.strftime("%d/%m %H:00"),
            "value": int(row["failed"] or 0) if row else 0,
            "events": int(row["events"] or 0) if row else 0,
        })

    severity_rows = conn.execute(
        "SELECT severidad, COUNT(*) AS total FROM incidentes GROUP BY severidad"
    ).fetchall()
    severity = {key: 0 for key in SEVERIDADES}
    severity.update({row["severidad"]: int(row["total"]) for row in severity_rows})

    ip_rows = conn.execute(
        "SELECT ip, COUNT(*) AS failed FROM eventos WHERE exito=0 "
        "GROUP BY ip ORDER BY failed DESC, ip LIMIT 6"
    ).fetchall()
    top_ips = [{"ip": row["ip"], "failed": int(row["failed"])} for row in ip_rows]

    recent = _dict_rows(conn.execute(
        "SELECT * FROM incidentes ORDER BY fin DESC, id DESC LIMIT 8"
    ).fetchall())

    return {
        "metrics": {
            "events": total,
            "failed": failed,
            "success": success,
            "active_incidents": active,
            "critical_active": critical,
            "unique_ips": ip_count,
            "failure_rate": round((failed * 100 / total) if total else 0, 1),
            "success_rate": round((success * 100 / total) if total else 0, 1),
        },
        "timeline": daily,
        "hourly": hourly,
        "severity": severity,
        "top_ips": top_ips,
        "recent": recent,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "latest_event": latest.isoformat(timespec="seconds"),
        "period": period,
    }


def _incident_list(conn, state=None, severity=None, q=""):
    conditions, params = [], []
    if state in ESTADOS:
        conditions.append("estado=?")
        params.append(state)
    if severity in SEVERIDADES:
        conditions.append("severidad=?")
        params.append(severity)
    if q:
        conditions.append("(ip LIKE ? OR tipo LIKE ? OR usuarios LIKE ?)")
        params.extend([f"%{q}%"] * 3)
    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = (
        "SELECT * FROM incidentes" + where +
        " ORDER BY CASE severidad WHEN 'critica' THEN 0 WHEN 'alta' THEN 1 ELSE 2 END, fin DESC, id DESC"
    )
    return _dict_rows(conn.execute(sql, params).fetchall())


def _incident_detail(conn, incident_id):
    row = conn.execute("SELECT * FROM incidentes WHERE id=?", (incident_id,)).fetchone()
    if row is None:
        return None
    incident = dict(row)
    evidence = conn.execute(
        "SELECT ts, usuario, ip, exito, riesgo, crudo FROM eventos "
        "WHERE ip=? AND ts>=? AND ts<=? ORDER BY ts DESC LIMIT 40",
        (incident["ip"], incident["inicio"], incident["fin"]),
    ).fetchall()
    incident["evidence"] = _dict_rows(evidence)
    return incident


def servir(ruta_db, puerto=8000):
    token = secrets.token_urlsafe(32)
    valid_hosts = {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}
    export_permission = {"allowed": False, "scope": None}

    class Panel(BaseHTTPRequestHandler):
        server_version = "SentinelLogLocal/2.0"

        def _host_ok(self):
            return self.headers.get("Host", "") in valid_hosts

        def _json(self, status, payload, headers=None):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self):
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > 8192:
                raise ValueError("Solicitud demasiado grande")
            raw = self.rfile.read(length) if length else b"{}"
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("El cuerpo debe ser un objeto JSON")
            if not secrets.compare_digest(str(data.get("token", "")), token):
                raise PermissionError("Token CSRF no válido")
            return data

        def _file(self, path, base=STATIC):
            try:
                resolved = path.resolve(strict=True)
                resolved.relative_to(base.resolve())
            except (OSError, ValueError):
                self.send_error(404)
                return
            if not resolved.is_file():
                self.send_error(404)
                return
            body = resolved.read_bytes()
            content_type = mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
            if content_type in ("text/javascript", "application/javascript", "text/css", "text/html", "image/svg+xml"):
                content_type += "; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache" if resolved.name == "index.html" or resolved.name.startswith("fallback.") else "public, max-age=31536000, immutable")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self._host_ok():
                return self.send_error(404)
            url = urlparse(self.path)
            params = parse_qs(url.query)
            if url.path == "/api/session":
                return self._json(200, {"token": token, "application": "SentinelLog"})
            if url.path == "/api/overview":
                period = params.get("period", ["7d"])[0]
                if period not in ("7d", "30d"):
                    period = "7d"
                conn = conectar(ruta_db)
                try:
                    return self._json(200, _overview(conn, period))
                finally:
                    conn.close()
            if url.path == "/api/incidents":
                state = params.get("state", [None])[0]
                severity = params.get("severity", [None])[0]
                query = params.get("q", [""])[0][:80]
                conn = conectar(ruta_db)
                try:
                    return self._json(200, {"items": _incident_list(conn, state, severity, query)})
                finally:
                    conn.close()
            if url.path.startswith("/api/incidents/"):
                try:
                    incident_id = int(url.path.rsplit("/", 1)[-1])
                except ValueError:
                    return self._json(400, {"error": "Identificador inválido"})
                conn = conectar(ruta_db)
                try:
                    detail = _incident_detail(conn, incident_id)
                    if detail is None:
                        return self._json(404, {"error": "Incidente no encontrado"})
                    return self._json(200, detail)
                finally:
                    conn.close()
            if url.path == "/health":
                return self._json(200, {"status": "ok"})
            if url.path == "/" or url.path == "/index.html":
                index = STATIC / "index.html"
                if index.exists():
                    return self._file(index)
                if (FALLBACK / "index.html").exists():
                    return self._file(FALLBACK / "index.html", FALLBACK)
                message = (
                    "<h1>SentinelLog · interfaz pendiente de compilar</h1>"
                    "<p>Abre una terminal en la carpeta del proyecto y ejecuta:</p>"
                    "<pre>cd frontend\nnpm install\nnpm run build</pre>"
                    "<p>Después vuelve a cargar esta página.</p>"
                )
                body = ("<!doctype html><html lang='es'><meta charset='utf-8'><title>SentinelLog</title>"
                        "<body style='background:#080d18;color:#e8eef9;font:16px system-ui;padding:48px'>" + message + "</body></html>").encode()
                self.send_response(503)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if url.path in ("/fallback.css", "/fallback.js"):
                return self._file(FALLBACK / url.path.lstrip("/"), FALLBACK)
            if url.path.startswith("/assets/") or url.path == "/favicon.svg":
                return self._file(STATIC / unquote(url.path.lstrip("/")))
            self.send_error(404)

        def do_POST(self):
            if not self._host_ok():
                return self.send_error(404)
            url = urlparse(self.path)
            try:
                data = self._read_json()
            except PermissionError as exc:
                return self._json(403, {"error": str(exc)})
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                return self._json(400, {"error": "JSON inválido"})

            if url.path.startswith("/api/incidents/") and url.path.endswith("/status"):
                try:
                    incident_id = int(url.path.split("/")[-2])
                    state = data.get("estado")
                    conn = conectar(ruta_db)
                    try:
                        changed = cambiar_estado(conn, incident_id, state)
                    finally:
                        conn.close()
                    if not changed:
                        return self._json(404, {"error": "Incidente no encontrado"})
                    return self._json(200, {"ok": True, "id": incident_id, "estado": state})
                except (ValueError, TypeError):
                    return self._json(400, {"error": "Estado o identificador inválido"})

            if url.path == "/api/permissions/export":
                decision = data.get("decision")
                scope = data.get("scope", "once")
                if decision not in (None, "allow", "deny") or scope not in ("once", "session"):
                    return self._json(400, {"error": "Decisión o alcance inválido"})
                export_permission["allowed"] = decision == "allow"
                export_permission["scope"] = scope if decision == "allow" else None
                return self._json(200, {"ok": True, "allowed": export_permission["allowed"], "scope": export_permission["scope"]})

            if url.path == "/api/reports/export":
                if not export_permission["allowed"]:
                    return self._json(403, {"error": "AgentGate debe autorizar la exportación antes de continuar"})
                with tempfile.TemporaryDirectory(prefix="sentinellog-report-") as temp_dir:
                    conn = conectar(ruta_db)
                    try:
                        exportar(conn, carpeta=temp_dir)
                    finally:
                        conn.close()
                    buffer = BytesIO()
                    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                        for filename in ("incidentes.csv", "eventos.csv", "informe.md"):
                            archive.write(Path(temp_dir) / filename, arcname=filename)
                    payload = buffer.getvalue()
                if export_permission["scope"] == "once":
                    export_permission["allowed"] = False
                    export_permission["scope"] = None
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", 'attachment; filename="sentinellog-reportes.zip"')
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(payload)
                return
            self.send_error(404)

        def log_message(self, fmt, *args):
            pass

    print(f"Panel SentinelLog en http://127.0.0.1:{puerto}  (Ctrl+C para salir)")
    print("La interfaz se sirve desde sentinel/static; para desarrollo usa npm run dev en frontend/.")
    try:
        ThreadingHTTPServer(("127.0.0.1", puerto), Panel).serve_forever()
    except KeyboardInterrupt:
        pass
