import tempfile
import unittest
from pathlib import Path

from sentinel import db
from sentinel.webapp import _incident_detail, _incident_list, _overview


class WebAppDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = db.conectar(str(Path(self.tmp.name) / "test.db"))
        with self.conn:
            self.conn.executemany(
                "INSERT INTO eventos(ts,usuario,ip,exito,crudo) VALUES(?,?,?,?,?)",
                [
                    ("2026-12-13T02:10:00", "ana", "198.51.100.23", 0, "Failed password for ana"),
                    ("2026-12-13T02:10:03", "ana", "198.51.100.23", 0, "Failed password for ana again"),
                    ("2026-12-13T02:11:00", "ana", "198.51.100.23", 1, "Accepted password for ana"),
                ],
            )
            self.conn.execute(
                "INSERT INTO incidentes(tipo,ip,inicio,fin,severidad,intentos,usuarios,estado) "
                "VALUES(?,?,?,?,?,?,?,?)",
                ("acceso_comprometido", "198.51.100.23", "2026-12-13T02:10:00", "2026-12-13T02:11:00", "critica", 2, "ana", "abierto"),
            )

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_overview_returns_database_metrics_and_series(self):
        data = _overview(self.conn, "7d")
        self.assertEqual(data["metrics"]["events"], 3)
        self.assertEqual(data["metrics"]["failed"], 2)
        self.assertEqual(data["metrics"]["success"], 1)
        self.assertEqual(data["metrics"]["active_incidents"], 1)
        self.assertEqual(len(data["timeline"]), 7)
        self.assertEqual(len(data["hourly"]), 12)
        self.assertEqual(data["top_ips"][0]["ip"], "198.51.100.23")

    def test_incident_filters(self):
        all_items = _incident_list(self.conn)
        open_items = _incident_list(self.conn, state="abierto")
        critical_items = _incident_list(self.conn, severity="critica")
        not_found = _incident_list(self.conn, q="203.0.113.9")
        self.assertEqual(len(all_items), 1)
        self.assertEqual(len(open_items), 1)
        self.assertEqual(len(critical_items), 1)
        self.assertEqual(len(not_found), 0)

    def test_incident_detail_includes_related_evidence(self):
        detail = _incident_detail(self.conn, 1)
        self.assertIsNotNone(detail)
        self.assertEqual(len(detail["evidence"]), 3)
        self.assertEqual(detail["evidence"][0]["ip"], "198.51.100.23")
        self.assertIsNone(_incident_detail(self.conn, 999))


if __name__ == "__main__":
    unittest.main()
