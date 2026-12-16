"""Reglas de detección con ventana de tiempo deslizante."""
from bisect import bisect_left
from datetime import datetime, timedelta
from itertools import groupby

def _episodios(fallos, ventana):
    grupo = []
    for f in fallos:
        if grupo and f[0] - grupo[-1][0] > ventana:
            yield grupo
            grupo = []
        grupo.append(f)
    if grupo:
        yield grupo

def _maximos(grupo, ventana):
    """Máximo de intentos y de usuarios distintos dentro de una ventana."""
    i = intentos = usuarios = 0
    for j, (t, _) in enumerate(grupo):
        while t - grupo[i][0] > ventana:
            i += 1
        intentos = max(intentos, j - i + 1)
        usuarios = max(usuarios, len({u for _, u in grupo[i:j + 1]}))
    return intentos, usuarios

def _guardar(c, tipo, ip, inicio, fin, sev, intentos, usuarios):
    inicio, fin = inicio.isoformat(), fin.isoformat()
    previo = c.execute("SELECT * FROM incidentes WHERE tipo=? AND ip=? AND inicio<=? AND fin>=?",
                       (tipo, ip, fin, inicio)).fetchone()
    nombres = ", ".join(sorted(usuarios))
    if previo:
        estado = previo["estado"]
        if estado == "resuelto" and fin > previo["fin"]:
            estado = "abierto"  # el ataque continuó
        c.execute("UPDATE incidentes SET inicio=?,fin=?,severidad=?,intentos=?,usuarios=?,estado=? WHERE id=?",
                  (inicio, fin, sev, intentos, nombres, estado, previo["id"]))
        return 0
    c.execute("INSERT INTO incidentes(tipo,ip,inicio,fin,severidad,intentos,usuarios) VALUES(?,?,?,?,?,?,?)",
              (tipo, ip, inicio, fin, sev, intentos, nombres))
    return 1

def analizar(c, umbral=5, minutos=10, umbral_usuarios=4):
    """Devuelve cuántos incidentes nuevos se crearon."""
    ventana, nuevos = timedelta(minutes=minutos), 0
    filas = c.execute("SELECT ip,ts,usuario,exito FROM eventos ORDER BY ip,ts,id").fetchall()
    with c:
        for ip, grupo in groupby(filas, key=lambda r: r["ip"]):
            evs = [(datetime.fromisoformat(r["ts"]), r["usuario"], r["exito"]) for r in grupo]
            fallos = [(t, u) for t, u, ok in evs if not ok]
            for ep in _episodios(fallos, ventana):
                n, distintos = _maximos(ep, ventana)
                datos = (ep[0][0], ep[-1][0])
                usuarios = {u for _, u in ep}
                if n >= umbral:
                    sev = "alta" if len(ep) >= umbral * 4 else "media"
                    nuevos += _guardar(c, "fuerza_bruta", ip, *datos, sev, len(ep), usuarios)
                if distintos >= umbral_usuarios:
                    nuevos += _guardar(c, "rociado_contrasenas", ip, *datos, "alta", len(ep), usuarios)
            tiempos = [t for t, _ in fallos]
            for t, usuario, ok in evs:
                if not ok:
                    continue
                previos = bisect_left(tiempos, t) - bisect_left(tiempos, t - ventana)
                if previos >= umbral:
                    nuevos += _guardar(c, "acceso_comprometido", ip, t, t, "critica", previos, {usuario})
        _clasificar(c)
    return nuevos

def _clasificar(c):
    """bajo: acceso correcto; medio: fallo aislado; alto: fallo de un ataque;
    critico: acceso logrado tras un ataque."""
    c.execute("UPDATE eventos SET riesgo=CASE exito WHEN 1 THEN 'bajo' ELSE 'medio' END")
    for r in c.execute("SELECT tipo,ip,inicio,fin FROM incidentes").fetchall():
        exito = int(r["tipo"] == "acceso_comprometido")
        c.execute("UPDATE eventos SET riesgo=? WHERE ip=? AND ts BETWEEN ? AND ? AND exito=?",
                  ("critico" if exito else "alto", r["ip"], r["inicio"], r["fin"], exito))
