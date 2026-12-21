# Give LM Studio's chat (and Bionic) web search: adds the ddgs MCP server (MIT, DuckDuckGo/Bing/Brave
# metasearch, no key, no server to run) to ~/.lmstudio/mcp.json. Tools: search_text, extract_content (read a page).
# Needs uv (uvx). Keeps any other MCP servers already in the file; the old file is copied to mcp.json.bak first.
# The pipeline does not use this: vc research / vc new --research search in code (pipeline/brain/websearch.py).
$ErrorActionPreference = 'Stop'
$src = Join-Path $PSScriptRoot '..\config\lmstudio\mcp.json'
$dst = Join-Path $HOME '.lmstudio\mcp.json'
$want = Get-Content $src -Raw | ConvertFrom-Json
if (Test-Path $dst) {
    Copy-Item $dst "$dst.bak" -Force
    $have = Get-Content $dst -Raw | ConvertFrom-Json
    if (-not $have.mcpServers) { $have | Add-Member -NotePropertyName mcpServers -NotePropertyValue ([pscustomobject]@{}) }
} else {
    $have = [pscustomobject]@{ mcpServers = [pscustomobject]@{} }
}
foreach ($p in $want.mcpServers.PSObject.Properties) {
    $have.mcpServers | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value -Force
}
$uvx = (Get-Command uvx -ErrorAction SilentlyContinue).Source
if ($uvx) { $have.mcpServers.'web-search'.command = $uvx } else { Write-Warning 'uvx not found: install uv first' }
$json = $have | ConvertTo-Json -Depth 10
[IO.File]::WriteAllText($dst, $json, (New-Object Text.UTF8Encoding $false))
Write-Host "LM Studio MCP servers: $($have.mcpServers.PSObject.Properties.Name -join ', ') -> $dst"
Write-Host 'In LM Studio: Program > Integrations, switch web-search on; in a chat, allow its tool calls.'
