# Actualiza el índice de un .docx con Word y lo exporta a PDF junto al .docx.
# Uso: powershell -ExecutionPolicy Bypass -File exportar_pdf.ps1 <ruta.docx>
param([Parameter(Mandatory)][string]$Docx, [switch]$SoloWord)
$ErrorActionPreference = 'Stop'
$Docx = (Resolve-Path $Docx).Path
$Pdf = [IO.Path]::ChangeExtension($Docx, '.pdf')
$w = New-Object -ComObject Word.Application
$w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open($Docx, $false, $false)
  foreach ($t in $d.TablesOfContents) { $t.Update() }
  $d.Fields.Update() | Out-Null
  $d.Save()
  if ($SoloWord) {
    "Word actualizado: $Docx"
  } else {
    $d.ExportAsFixedFormat($Pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1)
    "PDF: $Pdf"
  }
} finally {
  if ($d) { $d.Close($false) }
  $w.Quit()
}
