import unittest
from sentinel import db, detector
from sentinel.dashboard import pagina

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.c = db.conectar(":memory:")

    def tearDown(self):
        self.c.close()

    def test_empty_dashboard_renders_charts_and_empty_states(self):
        html = pagina(self.c, "test-token")
        self.assertIn("Panel de seguridad", html)
        self.assertIn("Actividad de autenticación", html)
        self.assertIn("Sin incidentes detectados", html)
        self.assertIn("No hay intentos fallidos", html)

    def test_dashboard_uses_real_events_and_incidents(self):
        events = [
            (f"2026-01-01T00:00:0{i}", "root", "203.0.113.9", 0, f"failed-{i}")
            for i in range(5)
        ]
        db.guardar_eventos(self.c, events)
        detector.analizar(self.c)
        html = pagina(self.c, "token")
        self.assertIn(">5<", html)
        self.assertIn("203.0.113.9", html)
        self.assertIn("Fuerza bruta", html)
        self.assertIn("Incidentes por severidad", html)

    def test_search_input_is_escaped(self):
        html = pagina(self.c, "token", q='"><script>alert(1)</script>')
        self.assertNotIn('<input name="q" value=""><script>', html)
        self.assertIn("&lt;script&gt;", html)

if __name__ == "__main__":
    unittest.main()
