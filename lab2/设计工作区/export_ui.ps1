param(
    [string]$DrawioPath = '',
    [double]$Scale = 1.5
)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
if (-not $DrawioPath) { $DrawioPath = Join-Path $taskRoot 'tools\drawio\draw.io.exe' }
$drawExe = (Resolve-Path -LiteralPath $DrawioPath).Path
$uiRoot = Join-Path $taskRoot '实验2_241220152_严书珩\UI界面'
$sourcePath = Join-Path $uiRoot 'UI设计源文件.drawio'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'ui_manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json
$exportLog = @()
for ($i = 0; $i -lt $manifest.Count; $i++) {
    $item = $manifest[$i]
    $outPath = Join-Path $uiRoot ([System.IO.Path]::ChangeExtension($item.file, '.png'))
    $drawArgs = @('--export', '--format', 'png', '--page-index', ($i + 1).ToString(), '--scale', $Scale.ToString([Globalization.CultureInfo]::InvariantCulture), '--output', ('"' + $outPath + '"'), '--disable-update', '--timeout', '60', ('"' + $sourcePath + '"'))
    $process = Start-Process -FilePath $drawExe -ArgumentList $drawArgs -WindowStyle Hidden -PassThru -Wait
    if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $outPath)) { throw "Export failed: $($item.id), exit $($process.ExitCode)" }
    $exportLog += [pscustomobject]@{ id=$item.id; page=$i+1; file=[System.IO.Path]::GetFileName($outPath); exitCode=$process.ExitCode; bytes=(Get-Item -LiteralPath $outPath).Length }
    Write-Output "Exported $($item.id) ($($i+1)/$($manifest.Count))"
}
$checkRoot = Join-Path $PSScriptRoot '检查'
New-Item -ItemType Directory -Force -Path $checkRoot | Out-Null
$exportLog | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $checkRoot 'diagrams-net导出记录.json') -Encoding utf8
