# Bring this folder up to date with GitHub (fast-forward only: never overwrites your own edits).
# Files Claude copied here before they were committed are identical to GitHub's: those are cleared first.
$ErrorActionPreference = 'Continue'
Set-Location (Split-Path $PSScriptRoot -Parent)
git fetch origin
$incoming = @(git diff --name-only HEAD origin/main)
foreach ($f in $incoming) {
  if (-not (Test-Path -LiteralPath $f)) { continue }
  git ls-files --error-unmatch -- "$f" 2>$null | Out-Null
  if ($LASTEXITCODE -eq 0) { continue }                                   # tracked: git handles it
  $here = (git hash-object -- "$f").Trim()
  $there = (git rev-parse "origin/main:$f" 2>$null)
  if ($there -and $here -eq $there.Trim()) { Remove-Item -LiteralPath $f -Force; Write-Host "same as GitHub: $f" }
}
git merge --ff-only origin/main
if ($LASTEXITCODE -ne 0) { Write-Host 'Could not fast-forward: you have local changes. Commit them, then run this again.' -ForegroundColor Yellow }
git status -sb
