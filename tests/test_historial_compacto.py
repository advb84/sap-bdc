import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest


PARCHE = (Path(__file__).resolve().parents[1]
          / "plugins/sap-bdc-datos/herramientas/parche_cli_datasphere.py")
SERVIDOR = '''
# _resolve_datasphere_cli
# _dsp_entity_path
# _dsp_audit_tools_allowed
def esquema(enhanced, herramienta):
    return herramienta(input_schema=enhanced["get_task_history"]["inputSchema"])

async def llamar(name, arguments, result):
    if name == "otra":
        return None
    elif name == "get_task_history":
        if arguments.get("simulado"):
            return f"Task Execution History: {json.dumps(result, indent=2)}"
        return f"Task Execution History: {json.dumps(result, indent=2)}"
    # Phase 6

def build_dependency_graph():
    return None
'''


class HistorialCompactoTest(unittest.TestCase):
    def test_parche_es_opcional_conserva_todas_las_ejecuciones_y_es_idempotente(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            servidor = raiz / "sap_datasphere_mcp_server.py"
            servidor.write_text(SERVIDOR, encoding="utf-8")
            (raiz / "auth").mkdir()
            (raiz / "auth" / "authorization.py").write_text(
                '# "get_asset_variables": ToolPermission(\n', encoding="utf-8"
            )
            for _ in range(2):
                res = subprocess.run([sys.executable, "-B", str(PARCHE), str(servidor)],
                                     capture_output=True, text=True, check=False)
                self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
                if _ == 0:
                    primero = servidor.read_bytes()
                else:
                    self.assertEqual(servidor.read_bytes(), primero)

            funciones = {"json": json}
            exec(compile(primero, str(servidor), "exec"), funciones)
            entrada = {"get_task_history": {"inputSchema": {"properties": {"object_id": {}},
                                                           "required": ["object_id"]}}}
            esquema = funciones["esquema"](entrada, SimpleNamespace).input_schema
            self.assertEqual(esquema["properties"]["compact"]["type"], "boolean")
            self.assertEqual(esquema["required"], ["object_id"])

            ejecuciones = [{"logId": "A", "status": "FAILED", "activity": "RUN_CHAIN",
                            "startTime": "2026-12-01T10:00:00Z", "user": "omitido"},
                           {"logId": "B", "status": "COMPLETED", "runTime": 500}]
            original = {"totalRuns": 2, "history": ejecuciones}
            for simulado in (False, True):
                llamar = funciones["llamar"]
                normal = asyncio.run(llamar("get_task_history", {"simulado": simulado}, original))
                compacto = asyncio.run(llamar("get_task_history",
                                              {"simulado": simulado, "compact": True}, original))
                self.assertEqual(json.loads(normal.split(": ", 1)[1]), original)
                nuevo = json.loads(compacto.split(": ", 1)[1])
                self.assertEqual(nuevo["totalRuns"], 2)
                self.assertEqual(nuevo["history"], [{k: v for k, v in fila.items() if k != "user"}
                                                   for fila in ejecuciones])
