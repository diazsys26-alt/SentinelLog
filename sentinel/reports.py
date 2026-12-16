import csv, os, re
from .db import incidentes

CONSEJOS = {
    "fuerza_bruta": "Bloquear la IP y limitar intentos (fail2ban).",
    "rociado_contrasenas": "Bloquear la IP, revisar cuentas atacadas y exigir MFA.",
    "acceso_comprometido": "Cerrar la sesión, cambiar la clave y revisar la actividad posterior.",
}

def _celda(v):  # evita inyección de fórmulas en Excel
    s = str(v)
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s

def exportar(c, carpeta="reportes"):
    os.makedirs(carpeta, exist_ok=True)
    filas = incidentes(c)
    cols = ["id", "tipo", "ip", "inicio", "fin", "severidad", "intentos", "usuarios", "estado"]
    with open(os.path.join(carpeta, "incidentes.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows([_celda(r[k]) for k in cols] for r in filas)
    campos = ["ts", "usuario", "ip", "exito", "riesgo"]
    with open(os.path.join(carpeta, "eventos.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(campos)
        w.writerows([_celda(r[k]) for k in campos] for r in c.execute("SELECT * FROM eventos ORDER BY ts"))
    with open(os.path.join(carpeta, "informe.md"), "w", encoding="utf-8") as f:
        f.write(f"# Informe de incidentes SentinelLog\n\nTotal: {len(filas)}\n")
        for r in filas:
            usuarios = re.sub(r"[^\w.,@ -]", "?", r["usuarios"])
            f.write(f"\n## #{r['id']} {r['tipo']} ({r['severidad']})\n"
                    f"- IP: {r['ip']}\n- Periodo: {r['inicio']} a {r['fin']}\n"
                    f"- Intentos fallidos: {r['intentos']}\n- Usuarios: {usuarios}\n"
                    f"- Estado: {r['estado']}\n- Acción sugerida: {CONSEJOS[r['tipo']]}\n")
