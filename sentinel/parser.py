"""Lee registros SSH (auth.log) o CSV (fecha,usuario,ip,resultado)."""
import csv, ipaddress, re
from datetime import datetime, timedelta

SSH = re.compile(
    r"^(?P<ts>[A-Z][a-z]{2}\s+\d+\s[\d:]{8}|\d{4}-\d\d-\d\dT[\d:]{8})\S*\s+\S+\s+"
    r"sshd(?:-session)?\[\d+\]:\s+(?P<res>Failed|Accepted) (?:password|publickey) for "
    r"(?:invalid user )?(?P<user>.*) from (?P<ip>\S+) port \d+(?: ssh2.*)?$")

def _fecha(texto, anio):
    if "T" in texto:
        return datetime.fromisoformat(texto)
    ahora = datetime.now()
    f = datetime.strptime(f"{anio or ahora.year} {texto}", "%Y %b %d %H:%M:%S")
    if not anio and f > ahora + timedelta(days=1):
        f = f.replace(year=f.year - 1)
    return f

def _evento(ts, usuario, ip, exito, crudo):
    ipaddress.ip_address(ip)  # descarta IP inválidas
    return (ts.isoformat(timespec="seconds"), usuario, ip, int(exito), crudo)

def leer(ruta, anio=None):
    """Devuelve (eventos, líneas_ignoradas)."""
    eventos, ignoradas = [], 0
    with open(ruta, encoding="utf-8", errors="replace", newline="") as f:
        if ruta.lower().endswith(".csv"):
            for fila in csv.DictReader(f):
                try:
                    res = fila["resultado"].strip().lower()
                    if res not in ("ok", "fail"):
                        raise ValueError
                    eventos.append(_evento(
                        datetime.fromisoformat(fila["fecha"]).replace(tzinfo=None),
                        fila["usuario"], fila["ip"], res == "ok", ",".join(map(str, fila.values()))))
                except (KeyError, ValueError, TypeError, AttributeError):
                    ignoradas += 1
        else:
            for linea in f:
                linea = linea.rstrip("\r\n")
                m = SSH.match(linea)
                try:
                    if not m:
                        raise ValueError
                    eventos.append(_evento(_fecha(m["ts"], anio), m["user"], m["ip"],
                                           m["res"] == "Accepted", linea))
                except ValueError:
                    ignoradas += 1
    return eventos, ignoradas
