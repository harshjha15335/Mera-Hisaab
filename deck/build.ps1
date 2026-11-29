# Builds deck/Mera-Hisaab-deck.pdf from deck/deck.html with headless Chrome (or Edge).
# Usage (from the repo root):  powershell -ExecutionPolicy Bypass -File deck/build.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $here "deck.html"
$out = Join-Path $here "Mera-Hisaab-deck.pdf"

$candidates = @(
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
)
$browser = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $browser) { throw "Chrome or Edge not found." }

$uri = ([System.Uri]$src).AbsoluteUri
& $browser --headless=new --disable-gpu --no-pdf-header-footer "--print-to-pdf=$out" $uri | Out-Null
Start-Sleep -Seconds 2
if (-not (Test-Path $out)) { throw "PDF was not written." }
$kb = [math]::Round((Get-Item $out).Length / 1KB)
Write-Output "Wrote $out ($kb KB) using $browser"
