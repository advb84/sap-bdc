import asyncio
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


PARCHE = (Path(__file__).resolve().parents[1]
          / "plugins/sap-bdc-datos/herramientas/parche_cli_datasphere.py")
SERVIDOR = '''
# _resolve_datasphere_cli _dsp_entity_path _dsp_compact_history
import os

async def handle_list_tools() -> list[Tool]:
    tools = [Tool(name=name) for name in ("test_connection", "get_task_history",
                                         "run_task_chain", "create_database_user", "future_tool")]
    _hidden = set()
    tools = [t for t in tools if t.name not in _hidden]
    return tools

async def handle_call_tool(name: str, arguments: dict | None) -> list[types.TextContent]:
    """Handle tool calls with validation, authorization, consent checks, and telemetry"""
    llamadas.append(name)
    return [types.TextContent(type="text", text=name)]
'''


class PerfilAuditoriaTest(unittest.TestCase):
    def test_filtra_catalogo_y_rechaza_llamada_directa_antes_del_despacho(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            servidor = raiz / "sap_datasphere_mcp_server.py"
            servidor.write_text(SERVIDOR, encoding="utf-8")
            (raiz / "auth").mkdir()
            (raiz / "auth/authorization.py").write_text(
                '# "get_asset_variables": ToolPermission(', encoding="utf-8")
            args = [sys.executable, "-B", str(PARCHE), str(servidor)]
            resultado = subprocess.run(args, capture_output=True, check=False)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            parcheado = servidor.read_bytes()
            resultado = subprocess.run(args, capture_output=True, check=False)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(servidor.read_bytes(), parcheado)

            llamadas = []
            api = {
                "llamadas": llamadas, "Tool": types.SimpleNamespace,
                "types": types.SimpleNamespace(TextContent=types.SimpleNamespace),
            }
            exec(compile(parcheado, str(servidor), "exec"), api)

            async def comprobar():
                with patch.dict(os.environ, {"DATASPHERE_TOOL_PROFILE": "auditoria"}):
                    listado = await api["handle_list_tools"]()
                    self.assertEqual({t.name for t in listado}, {"test_connection", "get_task_history"})
                    for nombre in ("run_task_chain", "create_database_user", "future_tool"):
                        respuesta = await api["handle_call_tool"](nombre, {})
                        self.assertIn("no permitida", respuesta[0].text)
                    await api["handle_call_tool"]("get_task_history", {})
                    self.assertEqual(llamadas, ["get_task_history"])
                with patch.dict(os.environ, {"DATASPHERE_TOOL_PROFILE": "lean"}):
                    self.assertIn("run_task_chain", {t.name for t in await api["handle_list_tools"]()})
                    await api["handle_call_tool"]("run_task_chain", {})
                    self.assertEqual(llamadas[-1], "run_task_chain")

            asyncio.run(comprobar())
