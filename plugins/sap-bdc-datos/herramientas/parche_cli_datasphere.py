# Parches de sap-datasphere-mcp 2.0.3 para el equipo (cada sección se aplica una sola vez):
#   1. CLI: encuentra el CLI de Datasphere en Windows y lo lanza contra el tenant del servidor (--host).
#   2. Parámetros: query_analytical_data y query_relational_entity aceptan "parameters" (input parameters
#      y variables de valor único) -> .../<entidad>(P1='v1',P2='v2')/Set; get_asset_variables funciona
#      (permiso y lector de $metadata que faltaban) y busca también en el $metadata analítico;
#      metadatos leídos en UTF-8; la sesión HTTP se abre antes de usarla.
#   4. Auditoría: lista cerrada de herramientas de solo lectura y rechazo antes de ejecutar.
# Si falta algún punto de anclaje (versión distinta del paquete), no escribe nada.
# Uso: <python del entorno> parche_cli_datasphere.py [ruta a sap_datasphere_mcp_server.py]
import pathlib, re, sys, sysconfig

f = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else \
    pathlib.Path(sysconfig.get_paths()["purelib"]) / "sap_datasphere_mcp_server.py"
fa = f.parent / "auth" / "authorization.py"
s = f.read_text(encoding="utf-8")
a = fa.read_text(encoding="utf-8")
s0, a0 = s, a
hechos = []


def sustituir(texto, viejo, nuevo, donde, veces=1):
    n = texto.count(viejo)
    if n != veces:
        print(f"[ERROR] {donde}: esperaba {veces} coincidencia(s) y hay {n}. No se ha modificado nada.")
        sys.exit(2)
    return texto.replace(viejo, nuevo)


# ------------------------------------------------------------------ 1. CLI
if "_resolve_datasphere_cli" not in s:
    helper = '''
import shutil as _shutil
def _resolve_datasphere_cli():
    p = os.getenv("DATASPHERE_CLI_PATH") or _shutil.which("datasphere")
    if not p and os.name == "nt":
        cand = os.path.join(os.getenv("APPDATA", ""), "npm", "datasphere.cmd")
        if os.path.exists(cand):
            p = cand
    return p or "datasphere"
DATASPHERE_CLI = _resolve_datasphere_cli()
def _dsp_host_args():
    url = (os.getenv("DATASPHERE_BASE_URL") or "").rstrip("/")
    return ["--host", url] if url else []
'''
    s = sustituir(s, "load_dotenv()\n", "load_dotenv()\n" + helper, "CLI: load_dotenv")
    s = s.replace('["datasphere",', '[DATASPHERE_CLI,')
    s = re.sub(r'^(\s*)"datasphere", "dbusers"', r'\1DATASPHERE_CLI, "dbusers"', s, flags=re.M)
    s = s.replace('"--space", space_id', '"--space", space_id, *_dsp_host_args()')
    hechos.append("CLI")

# ------------------------------------------------------------------ 2. Parámetros
if "_dsp_entity_path" not in s:
    helper2 = '''
# --- parche equipo SAP BDC: parámetros en consultas OData ---
_DSP_PARAM_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
def _dsp_entity_path(entity, parameters=None):
    """Segmento de entidad, con parámetros si los hay: Entidad(P1='v1',P2=3)/Set (cada parte codificada)."""
    if not parameters:
        return _seg(entity)
    if isinstance(parameters, str):
        try:
            parameters = json.loads(parameters)
        except ValueError:
            raise ValueError("parameters debe ser un objeto {nombre: valor} (o ese objeto en JSON)")
    if not isinstance(parameters, dict):
        raise ValueError("parameters debe ser un objeto {nombre: valor}")
    partes = []
    for k, v in parameters.items():
        if not _DSP_PARAM_NAME.match(str(k)):
            raise ValueError(f"nombre de parámetro no válido: {k!r}")
        if isinstance(v, bool) or v is None or isinstance(v, (list, dict)):
            raise ValueError(f"valor no válido para {k}: solo un texto o un número (OData no admite varios valores)")
        if isinstance(v, (int, float)):
            lit = repr(v)
        else:
            lit = "'" + quote(str(v).replace("'", "''"), safe="") + "'"
        partes.append(f"{k}={lit}")
    return f"{_seg(entity)}({','.join(partes)})/Set"

def _dsp_params_from_metadata(xml_text):
    """Parámetros declarados en un $metadata OData (EntityType ...Parameters)."""
    import xml.etree.ElementTree as _ET
    try:
        root = _ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    except Exception:
        return []
    out = []
    for et in root.iter():
        if et.tag.endswith("EntityType") and (et.get("Name") or "").endswith("Parameters"):
            for p in et:
                if p.tag.split("}")[-1] == "Property":
                    out.append({"name": p.get("Name"), "type": p.get("Type"),
                                "required": p.get("Nullable", "true") == "false"})
    return out

async def _dsp_session():
    """Sesión HTTP del conector, abierta si aún no lo está (varias herramientas la usaban sin abrirla)."""
    if datasphere_connector._session is None:
        import aiohttp as _aio
        datasphere_connector._session = _aio.ClientSession()
    return datasphere_connector._session

def _dsp_parse_metadata(xml_text):
    """Columnas de la entidad principal y parámetros de un $metadata OData."""
    import xml.etree.ElementTree as _ET
    cols = []
    try:
        root = _ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
        for et in root.iter():
            if et.tag.endswith("EntityType") and not (et.get("Name") or "").endswith("Parameters"):
                cols = [{"name": p.get("Name"), "type": p.get("Type")} for p in et
                        if p.tag.split("}")[-1] == "Property"]
                if cols:
                    break
    except Exception:
        pass
    return {"variables": _dsp_params_from_metadata(xml_text), "filters": [], "columns": cols}

_DSP_PARAMS_SCHEMA = {
    "type": "object",
    "additionalProperties": {"type": ["string", "number"]},
    "description": (
        "Input parameters / variables of the asset, as {name: value} (e.g. {\\"P_YEAR\\": \\"2026\\"}). "
        "Required when the asset declares mandatory parameters: list them first with get_asset_variables. "
        "Builds the OData path <entity>(P='v')/Set. Only single values: SAP Datasphere OData does not "
        "support variables with multiple values, ranges or intervals (KBA 3501298)."
    ),
}
'''
    s = sustituir(s, "\ndef _seg(value) -> str:", helper2 + "\ndef _seg(value) -> str:", "Parámetros: _seg")

    # Esquema de las dos herramientas
    s = sustituir(s, "    tools = [t for t in tools if t.name not in _hidden]\n",
                  "    for _t in tools:\n"
                  "        if _t.name in (\"query_analytical_data\", \"query_relational_entity\"):\n"
                  "            _t.input_schema.setdefault(\"properties\", {})[\"parameters\"] = dict(_DSP_PARAMS_SCHEMA)\n"
                  "    tools = [t for t in tools if t.name not in _hidden]\n",
                  "Parámetros: lista de herramientas")

    # query_analytical_data
    s = sustituir(s, '        entity_set = arguments["entity_set"]\n',
                  '        entity_set = arguments["entity_set"]\n'
                  '        try:\n'
                  '            _ent_path = _dsp_entity_path(entity_set, arguments.get("parameters"))\n'
                  '        except ValueError as _pe:\n'
                  '            return [types.TextContent(type="text", text=f"Invalid parameters: {_pe}")]\n',
                  "Parámetros: query_analytical_data (argumentos)")
    s = sustituir(s, 'endpoint = f"/api/v1/datasphere/consumption/analytical/{_seg(space_id)}/{_seg(asset_id)}/{_seg(entity_set)}"',
                  'endpoint = f"/api/v1/datasphere/consumption/analytical/{_seg(space_id)}/{_seg(asset_id)}/{_ent_path}"',
                  "Parámetros: query_analytical_data (ruta)")

    # query_relational_entity
    s = sustituir(s, '        entity_name = arguments["entity_name"]\n        filter_expr = arguments.get("filter")\n',
                  '        entity_name = arguments["entity_name"]\n'
                  '        try:\n'
                  '            _ent_path = _dsp_entity_path(entity_name, arguments.get("parameters"))\n'
                  '        except ValueError as _pe:\n'
                  '            return [types.TextContent(type="text", text=f"Invalid parameters: {_pe}")]\n'
                  '        filter_expr = arguments.get("filter")\n',
                  "Parámetros: query_relational_entity (argumentos)")
    s = sustituir(s, '            # Build OData query for ETL extraction with 3-level path\n'
                     '            endpoint = f"/api/v1/datasphere/consumption/relational/{_seg(space_id)}/{_seg(asset_id)}/{_seg(entity_name)}"',
                  '            # Build OData query for ETL extraction with 3-level path\n'
                  '            endpoint = f"/api/v1/datasphere/consumption/relational/{_seg(space_id)}/{_seg(asset_id)}/{_ent_path}"',
                  "Parámetros: query_relational_entity (ruta)")

    # get_asset_variables: relacional y, si no hay parámetros, analítico
    ini = s.index('text="Error: OAuth connector not initialized. Cannot retrieve asset variables."')
    a_ini = s.index("            import aiohttp\n", ini)
    a_fin = s.index("            result = {", a_ini)
    s = s[:a_ini] + '''            import aiohttp
            headers = await datasphere_connector._get_headers()
            headers['Accept'] = 'application/xml'
            parsed, _origen, _errs = None, None, []
            for _kind in ("relational", "analytical"):
                url = f"{DATASPHERE_CONFIG['base_url'].rstrip('/')}/api/v1/datasphere/consumption/{_kind}/{_seg(space_id)}/{_seg(asset_id)}/$metadata"
                async with datasphere_connector._session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    if response.status >= 400:
                        _errs.append(f"{_kind}: HTTP {response.status}")
                        continue
                    xml_content = await response.text(encoding="utf-8", errors="replace")
                _p = _dsp_parse_metadata(xml_content)
                _vars = _p["variables"]
                if parsed is None or _vars:
                    parsed, _origen = _p, _kind
                    parsed["variables"] = _vars
                if _vars:
                    break
            if parsed is None:
                raise RuntimeError("; ".join(_errs) or "metadata not available")
''' + s[a_fin:]
    s = sustituir(s, '"note": "Variables and filter annotations are exposed in $metadata as of SAP Datasphere wave 2026.10. Bind variables using (param=val) or Set syntax when consuming the asset."',
                  '"metadata_source": _origen,\n                "note": "Pass them in the parameters argument of query_analytical_data / query_relational_entity. Only single values are supported by the OData API."',
                  "Parámetros: get_asset_variables (nota)")

    # Metadatos y respuestas de texto en UTF-8 (etiquetas con tildes)
    s = s.replace("await response.text()", 'await response.text(encoding="utf-8", errors="replace")')
    # Sesión HTTP abierta antes de usarla
    s = s.replace("async with datasphere_connector._session.get(", "async with (await _dsp_session()).get(")
    hechos.append("Parámetros")

if '"get_asset_variables": ToolPermission(' not in a:
    a = sustituir(a, '        "query_analytical_data": ToolPermission(',
                  '        "get_asset_variables": ToolPermission(\n'
                  '            tool_name="get_asset_variables",\n'
                  '            permission_level=PermissionLevel.READ,\n'
                  '            category=ToolCategory.METADATA,\n'
                  '            requires_consent=False,\n'
                  '            description="List input parameters and variables of an asset",\n'
                  '            risk_level="low"\n'
                  '        ),\n'
                  '        "query_analytical_data": ToolPermission(',
                  "Permiso get_asset_variables")
    hechos.append("Permiso get_asset_variables")

# ------------------------------------------------------------------ 3. Historial compacto opcional
if "_dsp_compact_history" not in s:
    esquema = 'input_schema=enhanced["get_task_history"]["inputSchema"]'
    s = sustituir(s, esquema, '''input_schema={
                **enhanced["get_task_history"]["inputSchema"],
                "properties": {
                    **enhanced["get_task_history"]["inputSchema"]["properties"],
                    "compact": {"type": "boolean", "description": "Include only fields needed to monitor runs."}
                }
            }''', "Historial: esquema")
    helper = '''
def _dsp_compact_history(result):
    fields = ("logId", "status", "startTime", "endTime", "runTime", "activity")
    history = [{key: run[key] for key in fields if key in run} for run in result["history"]]
    return json.dumps(dict(result, history=history), separators=(",", ":"))

'''
    s = sustituir(s, 'def build_dependency_graph(', helper + 'def build_dependency_graph(', "Historial: función")
    inicio = s.index('    elif name == "get_task_history":')
    fin = s.index('    # Phase 6', inicio)
    tramo = s[inicio:fin]
    tramo = sustituir(tramo, 'json.dumps(result, indent=2)',
        "_dsp_compact_history(result) if arguments.get('compact') is True else json.dumps(result, indent=2)",
        "Historial: modo real y simulado", veces=2)
    s = s[:inicio] + tramo + s[fin:]
    hechos.append("Historial compacto")

# ------------------------------------------------------------------ 4. Perfil de auditoría
if "_dsp_audit_tools_allowed" not in s:
    helper = """
_DSP_AUDIT_TOOLS = frozenset({
    "test_connection", "list_spaces", "get_space_info", "get_space_assets",
    "list_catalog_assets", "get_asset_details", "get_asset_by_compound_key",
    "get_object_definition", "get_deployed_objects", "get_asset_variables",
    "search_tables", "get_table_schema", "get_analytical_metadata",
    "get_relational_entity_metadata", "list_relational_entities",
    "list_analytical_datasets", "get_analytical_model", "get_task_status",
    "get_task_history", "get_task_log",
})


def _dsp_audit_tools_allowed(name):
    profile = os.environ.get("DATASPHERE_TOOL_PROFILE", "lean").strip().lower()
    return profile != "auditoria" or name in _DSP_AUDIT_TOOLS


"""
    lista = "async def handle_list_tools() -> list[Tool]:"
    s = sustituir(s, lista, helper + lista, "Auditoría: definición de herramientas")
    s = sustituir(s, "    tools = [t for t in tools if t.name not in _hidden]",
                  "    tools = [t for t in tools if t.name not in _hidden and _dsp_audit_tools_allowed(t.name)]",
                  "Auditoría: listado filtrado")
    ancla = '    """Handle tool calls with validation, authorization, consent checks, and telemetry"""'
    s = sustituir(s, ancla, ancla + """
    if not _dsp_audit_tools_allowed(name):
        return [types.TextContent(
            type="text",
            text=">>> Perfil de auditoría <<<\\nHerramienta no permitida en este perfil de solo lectura."
        )]
""", "Auditoría: control antes de ejecutar")
    hechos.append("Perfil de auditoría")

# get_task_log in 2.0.3 passes headers={"Accept": ...} to the authenticated GET.
if 'headers={"Accept": accept_header}' in s:
    fc = f.parent / "auth" / "datasphere_auth_connector.py"
    c = c0 = fc.read_text(encoding="utf-8")
    marcador = "# SAP BDC: Accept por petición"
    if marcador not in c:
        c = sustituir(c, "        data: Optional[Dict[str, Any]] = None\n    ) -> Dict[str, Any]:",
                      "        data: Optional[Dict[str, Any]] = None,\n"
                      "        *, accept: Optional[str] = None\n    ) -> Dict[str, Any]:",
                      "Task log: firma HTTP")
        for sangria in (8, 20):
            inicio = "\n" + " " * sangria
            ancla = inicio + "headers = await self._get_headers()\n"
            # La otra llamada de nivel 12 pertenece a la prueba de conexión.
            c = sustituir(c, ancla, inicio + "headers = await self._get_headers()" +
                          inicio + "if accept is not None:  " + marcador +
                          inicio + "    headers = {**headers, 'Accept': accept}\n",
                          "Task log: negociación HTTP")
        c = sustituir(c, "async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None)",
                      "async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, "
                      "*, accept: Optional[str] = None)", "Task log: firma GET")
        c = sustituir(c, "return await self._make_request('GET', endpoint, params=params)",
                      "return await self._make_request('GET', endpoint, params=params, accept=accept)",
                      "Task log: llamada GET")
    s = sustituir(s, 'headers={"Accept": accept_header}', 'accept=accept_header', "Task log: formato")
    hechos.append("Detalle de ejecución")
else:
    fc = None


if not hechos:
    print("El parche ya estaba aplicado: " + str(f))
    sys.exit(0)

compile(s, str(f), "exec")
compile(a, str(fa), "exec")
if fc is not None and c != c0:
    compile(c, str(fc), "exec")
    if not pathlib.Path(str(fc) + ".bak").exists():
        pathlib.Path(str(fc) + ".bak").write_text(c0, encoding="utf-8")
    fc.write_text(c, encoding="utf-8")
if s != s0:
    if not pathlib.Path(str(f) + ".bak").exists():
        pathlib.Path(str(f) + ".bak").write_text(s0, encoding="utf-8")
    f.write_text(s, encoding="utf-8")
if a != a0:
    if not pathlib.Path(str(fa) + ".bak").exists():
        pathlib.Path(str(fa) + ".bak").write_text(a0, encoding="utf-8")
    fa.write_text(a, encoding="utf-8")
print("Parche aplicado (" + ", ".join(hechos) + ") en", f)
