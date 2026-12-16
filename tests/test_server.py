"""Pruebas de extremo a extremo del servidor HTTP local (sin dependencias externas)."""
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from sentinel import webapp


def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _get(puerto, ruta):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{puerto}{ruta}", timeout=3) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


class ServidorTests(unittest.TestCase):
    def _arrancar(self, static_dir):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        puerto = _puerto_libre()
        parche = mock.patch.object(webapp, "STATIC", Path(static_dir))
        parche.start()
        self.addCleanup(parche.stop)
        hilo = threading.Thread(
            target=webapp.servir, args=(str(Path(tmp.name) / "t.db"), puerto), daemon=True)
        hilo.start()
        for _ in range(50):
            try:
                if _get(puerto, "/health")[0] == 200:
                    return puerto
            except OSError:
                time.sleep(0.1)
        self.fail("El servidor no arrancó")

    def test_sin_build_react_sirve_el_panel_de_respaldo(self):
        vacio = tempfile.TemporaryDirectory()
        self.addCleanup(vacio.cleanup)
        puerto = self._arrancar(vacio.name)
        estado, cuerpo = _get(puerto, "/")
        self.assertEqual(estado, 200)
        self.assertIn("fallback.css", cuerpo)
        self.assertEqual(_get(puerto, "/fallback.js")[0], 200)
        self.assertEqual(_get(puerto, "/fallback.css")[0], 200)

    def test_con_build_react_tiene_prioridad(self):
        build = tempfile.TemporaryDirectory()
        self.addCleanup(build.cleanup)
        (Path(build.name) / "index.html").write_text("<html>REACT-BUILD</html>", encoding="utf-8")
        puerto = self._arrancar(build.name)
        estado, cuerpo = _get(puerto, "/")
        self.assertEqual(estado, 200)
        self.assertIn("REACT-BUILD", cuerpo)

    def test_api_y_rutas_inexistentes(self):
        vacio = tempfile.TemporaryDirectory()
        self.addCleanup(vacio.cleanup)
        puerto = self._arrancar(vacio.name)
        self.assertEqual(_get(puerto, "/api/session")[0], 200)
        self.assertEqual(_get(puerto, "/api/overview")[0], 200)
        self.assertEqual(_get(puerto, "/no-existe")[0], 404)
        self.assertEqual(_get(puerto, "/assets/../../main.py")[0], 404)


if __name__ == "__main__":
    unittest.main()
