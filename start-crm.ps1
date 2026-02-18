# Start CRM chat server from the correct folder.
# Double-click or run: powershell -ExecutionPolicy Bypass -File start-crm.ps1
Set-Location $PSScriptRoot
Write-Host "Starting CRM from: $(Get-Location)"
Write-Host ""
& python crm-bridge/src/crm_http.py
