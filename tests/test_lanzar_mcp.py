import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


RUTA = (Path(__file__).resolve().parents[1]
        / "plugins/sap-bdc-datos/herramientas/lanzar_mcp.py")
spec = importlib.util.spec_from_file_location("lanzar_mcp", RUTA)
lanzador = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanzador)


class LanzarMcpTest(unittest.TestCase):
    def test_configuracion_por_workspace_y_alias(self):
        with tempfile.TemporaryDirectory() as carpeta:
            tenant = Path(carpeta) / "cliente-1"
            tenant.mkdir()
            (tenant / "tenant.cmd").write_text(
                'SET "DSP_HOST=https://dsp.example.invalid"\n'
                "set DSP_TOKEN_URL=https://oauth.example.invalid/oauth/token\n",
                encoding="utf-8-sig",
            )
            servidor = types.SimpleNamespace(main_sync=lambda: (
                os.environ["DATASPHERE_BASE_URL"], os.environ["DATASPHERE_TOKEN_URL"],
                os.environ["DATASPHERE_TOOL_PROFILE"], os.environ["USE_MOCK_DATA"],
            ))
            with (patch.object(sys, "argv", [str(RUTA), tenant.name, carpeta]),
                  patch.dict(sys.modules, {"sap_datasphere_mcp_server": servidor}),
                  patch.dict(os.environ, {}),
                  patch.object(lanzador, "leer_credencial", return_value=("id", "prueba")) as cred):
                self.assertEqual(lanzador.main(), (
                    "https://dsp.example.invalid", "https://oauth.example.invalid/oauth/token",
                    "lean", "false",
                ))
                cred.assert_called_once_with(tenant.name)

    def test_rechaza_configuracion_insegura_antes_de_leer_credenciales(self):
        with tempfile.TemporaryDirectory() as carpeta:
            tenant = Path(carpeta) / "cliente"
            tenant.mkdir()
            (tenant / "tenant.cmd").write_text(
                "set DSP_HOST=https://dsp.example.invalid\n"
                "set DSP_TOKEN_URL=http://oauth.example.invalid/token\n",
                encoding="utf-8",
            )
            with patch.object(lanzador, "leer_credencial") as cred:
                for alias in ("../cliente", tenant.name):
                    with self.subTest(alias=alias):
                        with (patch.object(sys, "argv", [str(RUTA), alias, carpeta]),
                              patch("sys.stderr"), self.assertRaises(SystemExit) as salida):
                            lanzador.main()
                        self.assertEqual(salida.exception.code, 2)
                cred.assert_not_called()

    def test_definiciones_ambiguas_y_host_con_ruta_se_rechazan_antes_de_credenciales(self):
        for config in (
            "set DSP_HOST=https://uno.invalid\nSET DSP_HOST=https://dos.invalid\n",
            'SET "DSP_HOST=https://uno.invalid/otro"\n',
        ):
            with self.subTest(config=config), tempfile.TemporaryDirectory() as carpeta:
                tenant = Path(carpeta) / "cliente"
                tenant.mkdir()
                (tenant / "tenant.cmd").write_text(
                    config + "set DSP_TOKEN_URL=https://oauth.invalid/token\n", encoding="utf-8"
                )
                with (patch.object(sys, "argv", [str(RUTA), tenant.name, carpeta]),
                      patch.object(lanzador, "leer_credencial") as cred,
                      patch("sys.stderr"), self.assertRaises(SystemExit) as salida):
                    lanzador.main()
                self.assertEqual(salida.exception.code, 2)
                cred.assert_not_called()

    def test_auditoria_no_arranca_sin_control_y_rechaza_perfiles_desconocidos(self):
        with tempfile.TemporaryDirectory() as carpeta:
            tenant = Path(carpeta) / "cliente"
            tenant.mkdir()
            cfg = tenant / "tenant.cmd"
            modulo = Path(carpeta) / "servidor.py"
            modulo.write_text("# sin parche", encoding="utf-8")
            for perfil, codigo in (("auditoria", 4), ("desconocido", 2)):
                with self.subTest(perfil=perfil):
                    cfg.write_text(
                        "set DSP_HOST=https://dsp.invalid\n"
                        "set DSP_TOKEN_URL=https://oauth.invalid/token\n"
                        f"set DSP_MCP_PROFILE={perfil}\n", encoding="utf-8"
                    )
                    with (patch.object(sys, "argv", [str(RUTA), tenant.name, carpeta]),
                          patch.object(lanzador, "find_spec", return_value=types.SimpleNamespace(origin=modulo)),
                          patch.object(lanzador, "leer_credencial") as cred,
                          patch("sys.stderr"), self.assertRaises(SystemExit) as salida):
                        lanzador.main()
                    self.assertEqual(salida.exception.code, codigo)
                    cred.assert_not_called()
