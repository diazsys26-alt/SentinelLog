import os, tempfile, unittest
from sentinel import db, detector, parser, reports


def fallos(n, usuario="root", ip="203.0.113.9"):
    return [(f"2026-01-01T00:00:{i:02d}", usuario, ip, 0, f"linea{i}") for i in range(n)]

def tanda(minuto):
    return [(f"2026-01-01T00:{minuto:02d}:{i:02d}", "root", "203.0.113.9", 0, f"m{minuto}-{i}") for i in range(5)]

class Pruebas(unittest.TestCase):
    def test_ejemplo(self):
        c = db.conectar(":memory:")
        eventos, _ = parser.leer("tests/auth_prueba.log", anio=2026)
        db.guardar_eventos(c, eventos)
        self.assertEqual(detector.analizar(c), 4)
        self.assertEqual(detector.analizar(c), 0)
        self.assertEqual(db.incidentes(c)[0]["tipo"], "acceso_comprometido")
        niveles = dict(c.execute("SELECT riesgo, COUNT(*) FROM eventos GROUP BY riesgo").fetchall())
        self.assertEqual(niveles, {"alto": 14, "critico": 1, "medio": 1, "bajo": 1})

    def test_umbral_de_fuerza_bruta(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, fallos(4))
        self.assertEqual(detector.analizar(c), 0)
        db.guardar_eventos(c, fallos(5))
        self.assertEqual(detector.analizar(c), 1)
        self.assertEqual(db.incidentes(c)[0]["severidad"], "media")

    def test_csv_ignora_lineas_invalidas(self):
        filas = ["fecha,usuario,ip,resultado", "2026-01-01T10:00:00,ana,10.0.0.1,ok",
                 "2026-01-01T10:00:05,ana,10.0.0.1,fail", "2026-01-01T10:00:09,ana,999.1.1.1,fail",
                 "2026-01-01T10:00:12,ana,10.0.0.1,quizas"]
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "accesos.csv")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write("\n".join(filas))
            eventos, ignoradas = parser.leer(ruta)
        self.assertEqual((len(eventos), ignoradas), (2, 2))

    def test_cambiar_estado(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, fallos(5))
        detector.analizar(c)
        self.assertEqual(db.cambiar_estado(c, 1, "resuelto"), 1)
        self.assertEqual(db.cambiar_estado(c, 99, "resuelto"), 0)
        with self.assertRaises(ValueError):
            db.cambiar_estado(c, 1, "inventado")

    def test_rociado(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, [e for i, u in enumerate("abcd") for e in [(f"2026-01-01T00:0{i}:00", u, "10.0.0.2", 0, u)]])
        detector.analizar(c)
        self.assertEqual([r["tipo"] for r in db.incidentes(c)], ["rociado_contrasenas"])

    def test_acceso_comprometido(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, fallos(5) + [("2026-01-01T00:01:00", "root", "203.0.113.9", 1, "ok")])
        detector.analizar(c)
        self.assertEqual(db.incidentes(c)[0]["tipo"], "acceso_comprometido")

    def test_no_duplica_eventos(self):
        c = db.conectar(":memory:")
        self.assertEqual(db.guardar_eventos(c, fallos(5)), 5)
        self.assertEqual(db.guardar_eventos(c, fallos(5)), 0)

    def test_ampliar_incidente(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, fallos(5))
        detector.analizar(c)
        db.cambiar_estado(c, 1, "resuelto")
        detector.analizar(c)
        self.assertEqual(db.incidentes(c)[0]["estado"], "resuelto")
        db.guardar_eventos(c, fallos(8))
        self.assertEqual(detector.analizar(c), 0)
        r, = db.incidentes(c)
        self.assertEqual((r["intentos"], r["estado"]), (8, "abierto"))

    def test_unir_dos_incidentes(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, tanda(0) + tanda(15))
        self.assertEqual(detector.analizar(c), 2)
        db.cambiar_estado(c, 2, "investigando")
        db.guardar_eventos(c, tanda(8))
        detector.analizar(c)
        r, = db.incidentes(c)
        self.assertEqual(r["estado"], "investigando")

    def test_unir_conserva_datos_anteriores(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, tanda(0) + [("2026-01-01T00:08:00", "ana", "203.0.113.9", 0, "ana")])
        detector.analizar(c)
        c.execute("UPDATE incidentes SET severidad='alta'")
        detector.analizar(c, minutos=1)
        r, = db.incidentes(c)
        self.assertEqual((r["inicio"], r["fin"]), ("2026-01-01T00:00:00", "2026-01-01T00:08:00"))
        self.assertEqual((r["usuarios"], r["severidad"], r["intentos"]), ("ana, root", "alta", 6))

    def test_severidad_usa_la_ventana(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, tanda(0) + tanda(8) + tanda(16) + tanda(24))
        detector.analizar(c)
        r, = db.incidentes(c)
        self.assertEqual((r["intentos"], r["severidad"]), (10, "media"))

    def test_reporte_con_datos_maliciosos(self):
        c = db.conectar(":memory:")
        db.guardar_eventos(c, fallos(5, usuario="=1+1"))
        detector.analizar(c)
        with tempfile.TemporaryDirectory() as d:
            reports.exportar(c, d)
            for nombre in ("incidentes.csv", "eventos.csv"):
                with open(os.path.join(d, nombre), encoding="utf-8-sig") as f:
                    self.assertIn("'=1+1", f.read())

    def test_reporte_neutraliza_formulas(self):
        self.assertEqual(reports._celda("=1+1"), "'=1+1")
        self.assertEqual(reports._celda("ana"), "ana")

if __name__ == "__main__":
    unittest.main()
