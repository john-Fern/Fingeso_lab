# LAB6 · EX-S03 (RNF-06). Abre planillas XLSX en Microsoft Excel y entrega lo que Excel lee, en JSON.
#
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File tools/verificar_excel.ps1 a.xlsx b.xlsx
# Lo invoca backend/tests/test_sistema_exportacion.py. Abre cada archivo en solo lectura, sin
# mostrar Excel, y lo cierra sin guardar. Al terminar cierra el Excel que este script abrió,
# sin tocar otras ventanas de Excel que estuvieran abiertas antes.
#
# Excel rechaza llamadas COM mientras está ocupado (0x800AC472, 0x8001010A o 0x80010001). Cada
# llamada se reintenta hasta 60 s, y un fallo al cerrar no oculta lo que ya se leyó.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Archivos)

$ErrorActionPreference = 'Stop'
$OCUPADO = @(0x800AC472, 0x8001010A, 0x80010001) | ForEach-Object { [int]$_ }

function Test-Ocupado($Registro) {
    # PowerShell envuelve el error COM según sea método, lectura o asignación: se revisa toda la cadena.
    for ($e = $Registro.Exception; $e; $e = $e.InnerException) {
        if ($OCUPADO -contains $e.HResult) { return $true }
    }
    return $false
}

function Invoke-ConReintento([scriptblock]$Llamada) {
    for ($intento = 1; ; $intento++) {
        try {
            return & $Llamada
        } catch {
            if (-not (Test-Ocupado $_) -or $intento -ge 120) { throw }
            Start-Sleep -Milliseconds 500
        }
    }
}

$previos = @(Get-Process EXCEL -ErrorAction SilentlyContinue | ForEach-Object Id)
$excel = New-Object -ComObject Excel.Application
$salida = [ordered]@{ version = ''; archivos = @() }
try {
    Invoke-ConReintento { $excel.Visible = $false; $excel.DisplayAlerts = $false }
    $salida.version = Invoke-ConReintento { $excel.Version }
    foreach ($archivo in $Archivos) {
        $ruta = (Resolve-Path $archivo).Path
        $libro = Invoke-ConReintento { $excel.Workbooks.Open($ruta, 0, $true) }
        try {
            $salida.archivos += Invoke-ConReintento {
                # Por posición: Windows PowerShell 5.1 lee este archivo como ANSI y no conviene usar tildes.
                $hoja = $libro.Worksheets.Item(1)
                $detalle = $libro.Worksheets.Item(2)
                $partidas = @()
                foreach ($fila in 10..13) {
                    $partidas += , @($hoja.Cells.Item($fila, 2).Text, [int]$hoja.Cells.Item($fila, 4).Value2)
                }
                [ordered]@{
                    archivo                = (Split-Path $archivo -Leaf)
                    hojas                  = @($libro.Worksheets | ForEach-Object Name)
                    proyecto               = $hoja.Range('B3').Text
                    proyecto_tiene_formula = [bool]$hoja.Range('B3').HasFormula
                    numero                 = [int]$hoja.Range('B4').Value2
                    revisada               = $hoja.Range('B6').Text
                    partidas               = $partidas
                    cantidades_son_numeros = [bool](@(10..13 | Where-Object {
                        $excel.WorksheetFunction.IsNumber($hoja.Cells.Item($_, 4)) }).Count -eq 4)
                    filas_detalle          = [int]$detalle.UsedRange.Rows.Count - 1
                }
            }
        } finally {
            try { Invoke-ConReintento { $libro.Close($false) } } catch { }
            [void][Runtime.InteropServices.Marshal]::ReleaseComObject($libro)
        }
    }
} finally {
    try { Invoke-ConReintento { $excel.Quit() } } catch { }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
    Start-Sleep -Milliseconds 500
    Get-Process EXCEL -ErrorAction SilentlyContinue | Where-Object { $previos -notcontains $_.Id } | Stop-Process -Force
}
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$salida | ConvertTo-Json -Depth 6 -Compress
