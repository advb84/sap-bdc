import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/sap-bdc-datos/herramientas/sac_mcp.py"
SPEC = importlib.util.spec_from_file_location("sac_mcp", SCRIPT)
SAC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SAC)


class CatalogoTest(unittest.TestCase):
    def cliente(self, alias, historia):
        cliente = SAC.CatalogoSAC({
            "SAC_HOST": f"https://{alias}.sapanalytics.example",
            "SAC_TOKEN_URL": f"https://auth-{alias}.example/token",
            "SAC_CLIENT_ID": alias,
            "SAC_CLIENT_SECRET": "fake-secret",
        })
        cliente.leer_json = unittest.mock.Mock(side_effect=[
            {"access_token": "fake-token"}, [historia]
        ])
        return cliente

    def test_dos_tenants_y_cache(self):
        a = self.cliente("tenant-a", {
            "storyId": "1", "name": "Presupuesto A",
            "models": [{"id": "m1", "remoteConnection": {"host": "not-returned"}}, {"modelId": "legacy"}], "unrelated": "not-returned",
        })
        b = self.cliente("tenant-b", {"id": "1", "name": "Presupuesto B"})
        self.assertEqual(a.buscar(texto="presupuesto")["coincidencias"], 1)
        resultado = a.buscar(modelo_sac_id="m1")
        self.assertEqual(resultado["historias"][0]["nombre"], "Presupuesto A")
        self.assertEqual(resultado["consumo_datasphere"], "sin comprobar")
        self.assertNotIn("not-returned", json.dumps(resultado))
        self.assertTrue(resultado["historias"][0]["conexion_remota_visible"])
        self.assertEqual(resultado["historias"][0]["modelos_sac"], ["legacy", "m1"])
        self.assertEqual(b.buscar(modelo_sac_id="m1")["coincidencias"], 0)
        resultado_b = b.buscar()
        self.assertEqual(resultado_b["historias_sin_modelo_visible"], 1)
        self.assertEqual(resultado_b["historias"][0]["id"], "1")
        self.assertEqual(resultado_b["historias"][0]["nombre"], "Presupuesto B")
        for cliente, alias in [(a, "tenant-a"), (b, "tenant-b")]:
            oauth, historias = [c.args[0] for c in cliente.leer_json.call_args_list]
            self.assertEqual(oauth.get_method(), "POST")
            self.assertEqual(historias.get_method(), "GET")
            self.assertTrue(historias.full_url.endswith("/api/v1/stories?include=models"))
            self.assertEqual(historias.get_header("X-sap-sac-custom-auth"), "true")
            self.assertIsNone(oauth.get_header("X-sap-sac-custom-auth"))
            self.assertTrue(historias.full_url.startswith(f"https://{alias}."))
            self.assertNotIn(b"fake-secret", str(historias.headers).encode())

    def test_paginacion_y_error_sin_secretos(self):
        a = self.cliente("tenant-a", {})
        a.leer_json.side_effect = [
            {"access_token": "token"},
            [{"storyId": str(i)} for i in range(35)],
        ]
        primera = a.buscar(limite=30)
        self.assertEqual(len(primera["historias"]), 30)
        self.assertEqual(a.buscar(desde=primera["siguiente_desde"])["coincidencias"], 35)
        self.assertIsNone(a.buscar(desde=30)["siguiente_desde"])
        with patch.object(SAC, "catalogo", a), patch.object(
            a, "cargar", side_effect=ValueError("fake-secret")
        ):
            with self.assertRaisesRegex(RuntimeError, "^Consulta SAC fallida"):
                SAC.buscar_historias(refrescar=True)

    def test_rechaza_http_y_redirecciones(self):
        for url in ("http://example.test", "https://user@example.test"):
            with self.assertRaises(ValueError):
                SAC.url_segura(url, origen=True)
        self.assertIsNone(SAC.SinRedirecciones().redirect_request(
            None, None, 302, "", {}, "https://other.example"
        ))


    def test_copia_exige_confirmacion_y_habilitacion(self):
        c = self.cliente("tenant-a", {"id": "source", "name": "Plantilla"})
        confirmar = unittest.mock.Mock(return_value=False)
        with patch.object(SAC, "build_opener") as opener:
            self.assertEqual(SAC.copiar_historia_core(c, "source", "Pruebas", confirmar),
                             {"estado": "copia deshabilitada"})
            confirmar.assert_not_called()
            c.entorno["SAC_HABILITAR_COPIA"] = "1"
            self.assertEqual(SAC.copiar_historia_core(c, "source", "Pruebas", confirmar),
                             {"estado": "cancelado"})
            self.assertIn("Carpeta destino: Pruebas", confirmar.call_args.args[0])
            self.assertIn("tenant-a.sapanalytics.example", confirmar.call_args.args[0])
            opener.assert_not_called()
        self.assertEqual(c.leer_json.call_count, 2)

    def test_copia_csrf_post_unico_y_verificacion(self):
        c = self.cliente("tenant-a", {"id": "source", "name": "Plantilla"})
        c.entorno["SAC_HABILITAR_COPIA"] = "1"
        c.leer_json.side_effect = [
            {"access_token": "simulado"}, [{"id": "source"}], [{"id": "new"}]
        ]
        csrf = unittest.mock.MagicMock()
        csrf.__enter__.return_value.headers = {"x-csrf-token": "csrf-simulado"}
        copia = unittest.mock.MagicMock()
        copia.__enter__.return_value.status = 201
        copia.__enter__.return_value.read.return_value = b'{"id":"new"}'
        with patch.object(SAC, "build_opener") as build:
            http = build.return_value
            http.open.side_effect = [csrf, copia]
            resultado = SAC.copiar_historia_core(c, "source", "Pruebas & QA", lambda _: True)
        fetch, post = [call.args[0] for call in http.open.call_args_list]
        self.assertEqual(fetch.get_method(), "GET")
        self.assertEqual(fetch.get_header("X-csrf-token"), "fetch")
        self.assertEqual(post.get_method(), "POST")
        self.assertTrue(post.full_url.endswith("/api/v1/stories?copyFrom=source&copyTo=Pruebas+%26+QA"))
        self.assertEqual(post.get_header("X-csrf-token"), "csrf-simulado")
        self.assertTrue(resultado["verificada_en_listado"])
        self.assertEqual(resultado["id"], "new")

    def test_copia_no_reintenta_si_post_agota_tiempo(self):
        c = self.cliente("tenant-a", {"id": "source"})
        c.entorno["SAC_HABILITAR_COPIA"] = "1"
        csrf = unittest.mock.MagicMock()
        csrf.__enter__.return_value.headers = {"x-csrf-token": "simulado"}
        with patch.object(SAC, "build_opener") as build:
            http = build.return_value
            http.open.side_effect = [csrf, TimeoutError()]
            resultado = SAC.copiar_historia_core(c, "source", "Pruebas", lambda _: True)
        self.assertIn("sin verificar", resultado["estado"])
        self.assertEqual(http.open.call_count, 2)



if __name__ == "__main__":
    unittest.main()
