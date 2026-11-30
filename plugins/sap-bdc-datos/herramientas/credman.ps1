# Lee y guarda las credenciales OAuth de los tenants de cliente en el Administrador de credenciales de Windows
# (credencial genérica "sap-datasphere-mcp:<ALIAS>": usuario = Client ID, contraseña = Client Secret).
# Se carga con:  . "$PSScriptRoot\credman.ps1"
if (-not ('CredManDsp' -as [type])) {
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class CredManDsp {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct CREDENTIAL {
        public int Flags; public int Type; public string TargetName; public string Comment;
        public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
        public int CredentialBlobSize; public IntPtr CredentialBlob; public int Persist;
        public int AttributeCount; public IntPtr Attributes; public string TargetAlias; public string UserName;
    }
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CredReadW(string target, int type, int flags, out IntPtr cred);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CredWriteW(ref CREDENTIAL cred, int flags);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CredEnumerateW(string filter, int flags, out int count, out IntPtr creds);
    [DllImport("advapi32.dll")]
    static extern void CredFree(IntPtr cred);

    static string Secret(CREDENTIAL c) {
        return c.CredentialBlobSize > 0 ? Marshal.PtrToStringUni(c.CredentialBlob, c.CredentialBlobSize / 2) : "";
    }
    public static string[] Read(string target) {
        IntPtr p;
        if (!CredReadW(target, 1, 0, out p)) return null;
        try {
            CREDENTIAL c = (CREDENTIAL)Marshal.PtrToStructure(p, typeof(CREDENTIAL));
            return new string[] { c.UserName, Secret(c) };
        } finally { CredFree(p); }
    }
    public static void Write(string target, string user, string secret) {
        CREDENTIAL c = new CREDENTIAL();
        c.Type = 1; c.TargetName = target; c.UserName = user; c.Persist = 2;
        c.CredentialBlobSize = secret.Length * 2;
        c.CredentialBlob = Marshal.StringToCoTaskMemUni(secret);
        try {
            if (!CredWriteW(ref c, 0)) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        } finally { Marshal.FreeCoTaskMem(c.CredentialBlob); }
    }
    public static string[] Secrets(string filter) {
        int n; IntPtr p;
        if (!CredEnumerateW(filter, 0, out n, out p)) return new string[0];
        try {
            string[] r = new string[n];
            for (int i = 0; i < n; i++) {
                IntPtr ci = Marshal.ReadIntPtr(p, i * IntPtr.Size);
                r[i] = Secret((CREDENTIAL)Marshal.PtrToStructure(ci, typeof(CREDENTIAL)));
            }
            return r;
        } finally { CredFree(p); }
    }
}
'@
}

function Get-DspObjetivo([string]$Alias) { "sap-datasphere-mcp:$Alias" }
function Read-DspCredencial([string]$Alias) { [CredManDsp]::Read((Get-DspObjetivo $Alias)) }
function Write-DspCredencial([string]$Alias, [string]$ClientId, [string]$Secret) {
    [CredManDsp]::Write((Get-DspObjetivo $Alias), $ClientId, $Secret)
}
function Get-DspSecretos { [CredManDsp]::Secrets('sap-datasphere-mcp:*') }
