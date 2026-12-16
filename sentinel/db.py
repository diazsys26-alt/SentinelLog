import sqlite3

ESTADOS = ("abierto", "investigando", "resuelto", "falso_positivo")

def conectar(ruta="sentinel.db"):
    c = sqlite3.connect(ruta)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS eventos(
      id INTEGER PRIMARY KEY, ts TEXT, usuario TEXT, ip TEXT, exito INTEGER, crudo TEXT, riesgo TEXT DEFAULT 'bajo',
      UNIQUE(ts, crudo));
    CREATE TABLE IF NOT EXISTS incidentes(
      id INTEGER PRIMARY KEY, tipo TEXT, ip TEXT, inicio TEXT, fin TEXT,
      severidad TEXT, intentos INTEGER, usuarios TEXT, estado TEXT DEFAULT 'abierto');
    """)
    if "riesgo" not in [r["name"] for r in c.execute("PRAGMA table_info(eventos)")]:
        c.execute("ALTER TABLE eventos ADD COLUMN riesgo TEXT DEFAULT 'bajo'")
    return c

def guardar_eventos(c, eventos):
    antes = c.total_changes
    with c:
        c.executemany("INSERT OR IGNORE INTO eventos(ts,usuario,ip,exito,crudo) VALUES(?,?,?,?,?)", eventos)
    return c.total_changes - antes

def cambiar_estado(c, id_, estado):
    if estado not in ESTADOS:
        raise ValueError("Estado no válido")
    with c:
        return c.execute("UPDATE incidentes SET estado=? WHERE id=?", (estado, id_)).rowcount

def incidentes(c, estado=None):
    orden = "CASE severidad WHEN 'critica' THEN 0 WHEN 'alta' THEN 1 ELSE 2 END, fin DESC"
    if estado:
        return c.execute(f"SELECT * FROM incidentes WHERE estado=? ORDER BY {orden}", (estado,)).fetchall()
    return c.execute(f"SELECT * FROM incidentes ORDER BY {orden}").fetchall()
