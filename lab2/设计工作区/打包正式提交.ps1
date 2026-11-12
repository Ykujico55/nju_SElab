$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$name = '实验2_241220152_严书珩'
$folder = Join-Path $taskRoot $name
$report = Join-Path $folder '实验报告.pdf'
if (-not (Test-Path -LiteralPath $report)) {
    throw "请先将本人完成的实验报告放到：$report"
}
$reportBytes = [System.IO.File]::ReadAllBytes($report)
if ($reportBytes.Length -lt 5 -or [System.Text.Encoding]::ASCII.GetString($reportBytes, 0, 5) -ne '%PDF-') {
    throw '实验报告.pdf 不是有效的 PDF 文件头，请从编辑器导出 PDF。'
}
$uml = Get-ChildItem -LiteralPath (Join-Path $folder 'UML') -Filter '*.puml'
foreach ($source in $uml) {
    if (-not (Test-Path -LiteralPath ([System.IO.Path]::ChangeExtension($source.FullName, '.png')))) { throw "缺少配套PNG：$($source.Name)" }
}
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'ui_manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json
foreach ($item in $manifest) {
    if (-not (Test-Path -LiteralPath (Join-Path $folder ('UI界面\' + [System.IO.Path]::ChangeExtension($item.file, '.png'))))) { throw "缺少UI PNG：$($item.id)" }
}
$destination = Join-Path $taskRoot ($name + '.zip')
Compress-Archive -LiteralPath $folder -DestinationPath $destination -Force
Write-Output "已生成：$destination"
