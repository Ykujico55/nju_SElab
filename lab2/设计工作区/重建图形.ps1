param([string]$PlantUmlJar = '', [string]$DrawioPath = '')
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
if (-not $PlantUmlJar) { $PlantUmlJar = Join-Path $taskRoot 'tools\plantuml.jar' }
if (-not $DrawioPath) { $DrawioPath = Join-Path $taskRoot 'tools\drawio\draw.io.exe' }
& node (Join-Path $PSScriptRoot 'build_ui.mjs')
if ($LASTEXITCODE -ne 0) { throw 'UI源文件生成失败' }
& java '-DPLANTUML_LIMIT_SIZE=10000' -jar $PlantUmlJar -charset UTF-8 (Join-Path $taskRoot '实验2_241220152_严书珩\UML')
if ($LASTEXITCODE -ne 0) { throw 'PlantUML渲染失败' }
& (Join-Path $PSScriptRoot 'export_ui.ps1') -DrawioPath $DrawioPath
Write-Output 'UML和UI图形已重建。'
