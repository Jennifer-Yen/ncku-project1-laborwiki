param([string]$Model = 'qwen3:8b')
if ($Model) { $env:LABORWIKI_MODEL = $Model }
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
python -X utf8 (Join-Path $projectRoot 'server.py')
