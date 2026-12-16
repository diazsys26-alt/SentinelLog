import argparse
from sentinel import dashboard, db, detector, parser, reports

def alertas(c):
    abiertas = db.incidentes(c, "abierto")
    for r in abiertas:
        print(f"[{r['severidad'].upper()}] #{r['id']} {r['tipo']} desde {r['ip']} "
              f"({r['intentos']} fallos, {r['inicio']})")
    if not abiertas:
        print("Sin alertas abiertas.")

def positivo(v):
    n = int(v)
    if n < 1:
        raise argparse.ArgumentTypeError("debe ser mayor que 0")
    return n

def main():
    p = argparse.ArgumentParser(description="SentinelLog")
    p.add_argument("--db", default="sentinel.db")
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("analizar")
    a.add_argument("archivo")
    a.add_argument("--anio", type=int)
    a.add_argument("--umbral", type=positivo, default=5)
    a.add_argument("--ventana", type=positivo, default=10, help="minutos")
    a.add_argument("--usuarios", type=positivo, default=4)
    s.add_parser("alertas")
    s.add_parser("reporte")
    s.add_parser("panel").add_argument("--puerto", type=int, default=8000)
    e = s.add_parser("estado")
    e.add_argument("id", type=int)
    e.add_argument("nuevo", choices=db.ESTADOS)
    args = p.parse_args()

    if args.cmd == "panel":
        try:
            return dashboard.servir(args.db, args.puerto)
        except (OSError, OverflowError):
            raise SystemExit(f"No se pudo abrir el puerto {args.puerto}, prueba con --puerto")
    c = db.conectar(args.db)
    if args.cmd == "analizar":
        try:
            eventos, ignoradas = parser.leer(args.archivo, args.anio)
        except OSError as e:
            raise SystemExit(f"No se pudo leer {args.archivo}: {e.strerror}")
        guardados = db.guardar_eventos(c, eventos)
        nuevos = detector.analizar(c, args.umbral, args.ventana, args.usuarios)
        print(f"Eventos nuevos: {guardados} | líneas ignoradas: {ignoradas} | incidentes nuevos: {nuevos}")
        alertas(c)
    elif args.cmd == "alertas":
        alertas(c)
    elif args.cmd == "reporte":
        try:
            reports.exportar(c)
        except OSError as e:
            raise SystemExit(f"No se pudo crear el reporte (¿está abierto en Excel?): {e.strerror}")
        print("Reportes creados en la carpeta reportes/")
    else:
        print("Actualizado." if db.cambiar_estado(c, args.id, args.nuevo) else "No existe ese incidente.")

if __name__ == "__main__":
    main()
