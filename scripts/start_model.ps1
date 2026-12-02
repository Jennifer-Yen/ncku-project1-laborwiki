$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$ollamaExe = Join-Path $projectRoot '.runtime\ollama\ollama.exe'
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_CONTEXT_LENGTH = '8192'
if (Test-Path -LiteralPath $ollamaExe) {
    $env:OLLAMA_MODELS = Join-Path $projectRoot '.runtime\models'
    & $ollamaExe serve
} elseif (Get-Command ollama -ErrorAction SilentlyContinue) {
    & ollama serve
} else {
    throw '找不到 Ollama，請先從 https://ollama.com/download 安裝官方版本。'
}
