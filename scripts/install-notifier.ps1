param(
    [string]$Source = "$PSScriptRoot\..\services\notifier\publish"
)

$ErrorActionPreference = "Stop"

$sourceExe = Join-Path $Source "AlertPlatform.Notifier.exe"
$destination = Join-Path $env:LOCALAPPDATA "AlertPlatform\Notifier"
$destinationExe = Join-Path $destination "AlertPlatform.Notifier.exe"
$taskName = "AlertPlatformNotifier"

if (-not (Test-Path $sourceExe)) {
    throw "Notifier introuvable : $sourceExe. Publiez le notifier avant l'installation."
}

# Arrêter le notifier avant la mise à jour.
Get-Process AlertPlatform.Notifier -ErrorAction SilentlyContinue |
    Stop-Process -Force

New-Item -ItemType Directory -Force -Path $destination | Out-Null

Copy-Item -Path (Join-Path $Source "*") -Destination $destination -Recurse -Force

$action = New-ScheduledTaskAction -Execute $destinationExe
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$principal = New-ScheduledTaskPrincipal `
    -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Description "Démarrage automatique du notifier Alert Platform" `
    -Force | Out-Null

Start-ScheduledTask -TaskName $taskName

Write-Host "Notifier installé : $destinationExe"
Write-Host "Démarrage automatique configuré."
