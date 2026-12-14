# -*- coding: utf-8 -*-
"""Arranca el servidor MCP de SAP Datasphere para un tenant de cliente, sin credenciales en ficheros.

- URLs: de <workspace>\\<ALIAS>\\tenant.cmd (DSP_HOST, DSP_TOKEN_URL; opcional DSP_MCP_PROFILE, por defecto lean).
- Client ID y Secret: del Administrador de credenciales de Windows, credencial genérica
  "sap-datasphere-mcp:<ALIAS>" (la guarda conectar_tenant.ps1).

Se ejecuta con el Python del entorno del plugin sap-bdc-datos y arranca el servidor en este mismo proceso,
así que el protocolo MCP por stdio no pasa por intermediarios. Lo registra conectar_tenant.ps1.
"""
import ctypes
from importlib.util import find_spec
from pathlib import Path
import os
import re
import sys
from ctypes import wintypes
from urllib.parse import urlsplit

WORKSPACE = r'C:\Claude\tenants'


def fallo(msg, code):
    sys.stderr.write(f'lanzar_mcp: {msg}\n')
    sys.exit(code)


class CREDENTIAL(ctypes.Structure):
    _fields_ = [('Flags', wintypes.DWORD), ('Type', wintypes.DWORD), ('TargetName', wintypes.LPWSTR),
                ('Comment', wintypes.LPWSTR), ('LastWritten', wintypes.FILETIME),
                ('CredentialBlobSize', wintypes.DWORD), ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)),
                ('Persist', wintypes.DWORD), ('AttributeCount', wintypes.DWORD), ('Attributes', ctypes.c_void_p),
                ('TargetAlias', wintypes.LPWSTR), ('UserName', wintypes.LPWSTR)]


def leer_credencial(alias):
    advapi = ctypes.WinDLL('advapi32', use_last_error=True)
    advapi.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                 ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
    advapi.CredReadW.restype = wintypes.BOOL
    advapi.CredFree.argtypes = [ctypes.c_void_p]
    p = ctypes.POINTER(CREDENTIAL)()
    if not advapi.CredReadW(f'sap-datasphere-mcp:{alias}', 1, 0, ctypes.byref(p)):
        return None
    try:
        c = p.contents
        secreto = ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize).decode('utf-16-le')
        return c.UserName, secreto
    finally:
        advapi.CredFree(p)


def main():
    if len(sys.argv) < 2:
        fallo('uso: lanzar_mcp.py <ALIAS> [workspace]', 1)
    alias = sys.argv[1]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*', alias):
        fallo('alias de tenant inválido', 2)
    workspace = sys.argv[2] if len(sys.argv) > 2 else WORKSPACE
    cfg = os.path.join(workspace, alias, 'tenant.cmd')
    if not os.path.isfile(cfg):
        fallo(f'no existe {cfg}', 2)
    v = {}
    patron = re.compile(r'^\s*set\s+(?:"([A-Za-z_]+)=([^"]*)"|([A-Za-z_]+)=([^"]*))\s*$', re.IGNORECASE)
    claves = {'DSP_HOST', 'DSP_TOKEN_URL', 'DSP_MCP_PROFILE'}
    with open(cfg, encoding='utf-8-sig', errors='replace') as f:
        for linea in f:
            m = patron.fullmatch(linea.rstrip('\r\n'))
            if m:
                clave = (m[1] or m[3]).upper()
                if clave in claves:
                    if clave in v:
                        fallo(f'{clave} tiene varias definiciones en {cfg}', 2)
                    v[clave] = (m[2] if m[1] else m[4]).strip()
    if not v.get('DSP_HOST') or not v.get('DSP_TOKEN_URL'):
        fallo(f'faltan DSP_HOST o DSP_TOKEN_URL en {cfg}', 2)
    for clave in ('DSP_HOST', 'DSP_TOKEN_URL'):
        try:
            url = urlsplit(v[clave])
            valida = (url.scheme == 'https' and url.hostname and url.username is None
                      and not url.fragment and not re.search(r'[\s\\]', v[clave]))
            if clave == 'DSP_HOST':
                valida = valida and url.path in ('', '/') and not url.query
            _ = url.port
        except ValueError:
            valida = False
        if not valida:
            fallo(f'{clave} requiere una URL HTTPS válida sin credenciales', 2)
    perfil = (v.get('DSP_MCP_PROFILE') or 'lean').lower()
    if perfil not in {'lean', 'full', 'auditoria'}:
        fallo('DSP_MCP_PROFILE debe ser lean, full o auditoria', 2)
    if perfil == 'auditoria':
        spec = find_spec('sap_datasphere_mcp_server')
        try:
            codigo = Path(spec.origin).read_text(encoding='utf-8') if spec and spec.origin else ''
        except OSError:
            codigo = ''
        if ('and _dsp_audit_tools_allowed(t.name)' not in codigo
                or 'if not _dsp_audit_tools_allowed(name):' not in codigo):
            fallo('falta el control de solo lectura: ejecuta /sap-bdc-datos:configurar', 4)
    cred = leer_credencial(alias)
    if not cred:
        fallo(f"no hay credencial para '{alias}': ejecuta conectar_tenant.ps1 {alias}", 3)

    os.environ['USE_MOCK_DATA'] = 'false'
    os.environ['DATASPHERE_BASE_URL'] = v['DSP_HOST']
    os.environ['DATASPHERE_TOKEN_URL'] = v['DSP_TOKEN_URL']
    os.environ['DATASPHERE_TOOL_PROFILE'] = perfil
    os.environ['DATASPHERE_CLIENT_ID'], os.environ['DATASPHERE_CLIENT_SECRET'] = cred
    del cred

    from sap_datasphere_mcp_server import main_sync
    sys.argv = ['sap-datasphere-mcp']
    return main_sync()


if __name__ == '__main__':
    sys.exit(main())
