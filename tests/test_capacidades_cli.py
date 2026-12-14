from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias"))
import capacidades_cli


class CapacidadesCliTest(unittest.TestCase):
    def test_descubre_y_cachea_solo_la_familia_pedida(self):
        respuestas = {
            ("--version",): "2026.22.0",
            ("objects", "--help"): "Commands:\n  er-models [options]  modelos\n  services  servicios\n",
            ("objects", "er-models", "--help"): (
                "Commands:\n  read [options]  exportación en formato\n"
                "                    json\n  help [command]\n"
            ),
        }
        with tempfile.TemporaryDirectory() as carpeta:
            with patch.object(capacidades_cli, "ayuda", side_effect=lambda _, *args: respuestas[args]) as ayuda:
                for _ in range(2):
                    ficha = capacidades_cli.ficha(["cli"], "er-models", cache=Path(carpeta))
                    self.assertEqual(ficha["operaciones_anunciadas"], ["read"])
                with self.assertRaisesRegex(ValueError, "no anuncia"):
                    capacidades_cli.ficha(["cli"], "desconocido", cache=Path(carpeta))
                self.assertEqual(ayuda.call_count, 5)
