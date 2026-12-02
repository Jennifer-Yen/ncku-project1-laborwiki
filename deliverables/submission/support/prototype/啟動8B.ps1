$env:LABORWIKI_MODEL = "qwen3:8b"
Set-Location -LiteralPath $PSScriptRoot
python server.py
