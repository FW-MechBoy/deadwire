# Lee, sin cambiar nada, que esta en uso ahora. elegir: abre el selector de carpetas o archivos.
param([ValidateSet('contexto', 'elegir')][string]$Que, [string]$Tipo = 'carpeta')
$ErrorActionPreference = 'SilentlyContinue'; $ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
if ($Que -eq 'contexto') {
    $sh = New-Object -ComObject WScript.Shell
    $escritorios = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('CommonDesktopDirectory'), [Environment]::GetFolderPath('StartMenu'), [Environment]::GetFolderPath('CommonStartMenu')) | Where-Object { $_ }
    $dep = @{}; Get-Service | ForEach-Object { $dep[$_.Name] = @($_.DependentServices | Where-Object Status -eq 'Running' | ForEach-Object DisplayName) }
    $r = [ordered]@{
        servicios  = @(Get-CimInstance Win32_Service | ForEach-Object { [pscustomobject]@{ id = $_.Name; nombre = $_.DisplayName; que = $_.Description; ruta = $_.PathName; pid = $_.ProcessId; anda = $_.State -eq 'Running'; solo = $_.StartMode -eq 'Auto'; dependen = @($dep[$_.Name]) } })
        procesos   = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, Name, ExecutablePath, CommandLine | ForEach-Object { [pscustomobject]@{ pid = $_.ProcessId; padre = $_.ParentProcessId; nombre = $_.Name; ruta = "$($_.ExecutablePath)"; orden = "$($_.CommandLine)" } })
        tareas     = @(Get-ScheduledTask | Where-Object State -ne 'Disabled' | ForEach-Object { $n = $_.TaskName; foreach ($a in $_.Actions) { if ($a.Execute) { [pscustomobject]@{ nombre = $n; ruta = "$($a.Execute) $($a.Arguments) $($a.WorkingDirectory)" } } } })
        arranque   = @(Get-CimInstance Win32_StartupCommand | ForEach-Object { [pscustomobject]@{ nombre = $_.Name; ruta = $_.Command } })
        accesos    = @(Get-ChildItem $escritorios -Recurse -Filter *.lnk | ForEach-Object { $l = $sh.CreateShortcut($_.FullName); [pscustomobject]@{ nombre = $_.BaseName; ruta = "$($l.TargetPath) $($l.Arguments)" } })
        compartidas = @(Get-CimInstance Win32_Share | Where-Object { $_.Path -and $_.Name -notmatch '\$$' } | ForEach-Object { [pscustomobject]@{ nombre = $_.Name; ruta = $_.Path } })
        conexiones = @(Get-CimInstance -Namespace root/StandardCimv2 -Query 'SELECT LocalPort, LocalAddress, RemoteAddress, State, OwningProcess FROM MSFT_NetTCPConnection WHERE State = 2 OR State = 5' | ForEach-Object { [pscustomobject]@{ puerto = $_.LocalPort; local = $_.LocalAddress; remoto = $_.RemoteAddress; escucha = $_.CimInstanceProperties['State'].Value -eq 2; pid = $_.OwningProcess } })
        roles      = @(if (Get-Command Get-WindowsFeature) { Get-WindowsFeature | Where-Object { $_.Installed -and $_.FeatureType -eq 'Role' } | ForEach-Object DisplayName })
    }
} else {
    Add-Type -AssemblyName System.Windows.Forms
    $duena = New-Object Windows.Forms.Form -Property @{ TopMost = $true }
    if ($Tipo -eq 'archivo') { $d = New-Object Windows.Forms.OpenFileDialog; if ($d.ShowDialog($duena) -eq 'OK') { $r = $d.FileName } else { $r = '' } }
    else { $d = New-Object Windows.Forms.FolderBrowserDialog; if ($d.ShowDialog($duena) -eq 'OK') { $r = $d.SelectedPath } else { $r = '' } }
}
ConvertTo-Json -InputObject $r -Depth 5 -Compress
