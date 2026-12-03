<#
.SYNOPSIS
  Install Keyount (Windows port).
.DESCRIPTION
  Binary-first install: downloads keyount-windows-x64.zip from the
  latest GitHub release (standalone keyount.exe + keyount-tray.exe +
  wordcount.exe — no Python needed), installs to
  %LOCALAPPDATA%\keyount, registers TWO logon scheduled tasks
  (Keyount counter + Keyount Tray, both run as you, no admin), and
  starts them now.

  If the binary download fails (offline, no release yet), it falls
  back to installing the three Python files instead, which need
  Python 3.10+ with pythonw (python.org build recommended).

  Local only — the counter itself never uses the network.
  Safe to re-run.

  Two ways to run this:
    1. From a clone (repo root):
         powershell -ExecutionPolicy Bypass -File windows\install.ps1
    2. Without cloning, in PowerShell:
         irm https://raw.githubusercontent.com/ChandanShakya/keyount/main/windows/install.ps1 | iex
       Set $env:KEYOUNT_RELEASE_BASE to override the release
       download base URL (e.g. a fork), and $env:KEYOUNT_RAW_BASE
       to override the .py fallback download base URL.
#>
$ErrorActionPreference = "Stop"
# Windows PowerShell 5.1's Invoke-WebRequest progress bar makes
# downloads crawl and can leave the console waiting for an Enter
# keypress before the next step prints — silence it there only.
# PowerShell 7's progress bar works fine, so keep it.
if ($PSVersionTable.PSVersion.Major -lt 7) {
    $ProgressPreference = "SilentlyContinue"
    # Older Windows/PS 5.1 may default below TLS 1.2; GitHub needs it.
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
}

# Download with a lightweight console progress line. Used on
# PowerShell 5.1, where the built-in progress bar is broken-slow;
# prints percent + MB on one updating line instead.
function Get-FileWithProgress($Url, $OutFile) {
    $req = [System.Net.HttpWebRequest]::Create($Url)
    $req.UserAgent = "Keyount installer"
    $resp = $req.GetResponse()
    $total = $resp.ContentLength
    $stream = $resp.GetResponseStream()
    $fs = [System.IO.File]::Create($OutFile)
    $buffer = New-Object byte[] 65536
    $read = 0
    $lastPct = -1
    try {
        while (($n = $stream.Read($buffer, 0, $buffer.Length)) -gt 0) {
            $fs.Write($buffer, 0, $n)
            $read += $n
            if ($total -gt 0) {
                $pct = [int](100 * $read / $total)
                if ($pct -ne $lastPct) {
                    $lastPct = $pct
                    [Console]::Write("`rDownloading... $pct% ($([math]::Round($read / 1MB, 1)) MB / $([math]::Round($total / 1MB, 1)) MB)   ")
                }
            }
        }
    } finally {
        $fs.Close()
        $stream.Close()
        $resp.Close()
    }
    [Console]::WriteLine()
}

# Desktop shortcut "Keyount Report": regenerates report.html and
# opens it in the browser. $CliInvoke is the wordcount command
# line (exe path, or pythonw + script) as a single string.
function New-ReportShortcut($CliInvoke) {
    $desktop = [Environment]::GetFolderPath("Desktop")
    $lnk = Join-Path $desktop "Keyount Report.lnk"
    $reportHtml = Join-Path $env:USERPROFILE ".local\share\keyount\report.html"
    $shell = New-Object -ComObject WScript.Shell
    $sc = $shell.CreateShortcut($lnk)
    $sc.TargetPath = "powershell.exe"
    $sc.Arguments = "-WindowStyle Hidden -Command `"$CliInvoke report; Start-Process '$reportHtml'`""
    $sc.Description = "Open your Keyount local report"
    $sc.Save()
    Write-Host "Desktop shortcut created: Keyount Report"
}

$InstallDir = Join-Path $env:LOCALAPPDATA "keyount"
$TaskName = "Keyount"
$TrayTaskName = "Keyount Tray"

# Identify the current user by SID: bare $env:USERNAME fails on
# Microsoft-account / renamed-account machines (Register-ScheduledTask
# "parameter is incorrect" on UserId). The SID always resolves.
$CurrentSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$Principal = New-ScheduledTaskPrincipal -UserId $CurrentSid -LogonType Interactive -RunLevel Limited

Write-Host "== Keyount installer (Windows) =="

# 0. Migration from the pre-rebrand install (local-wordcounter):
# stop + delete the old scheduled task, move the old data dir if the
# new one is absent/empty, and remove the old install dir (scripts
# are reinstalled fresh below). counter_core.py also migrates the
# data/config dirs on first start; this covers the task + scripts.
$OldTaskName = "LocalWordCounter"
$OldInstallDir = Join-Path $env:LOCALAPPDATA "local-wordcounter"
$OldDataDir = Join-Path $env:USERPROFILE ".local\share\local-wordcounter"
$NewDataDir = Join-Path $env:USERPROFILE ".local\share\keyount"
# NB: don't probe with `schtasks /Query ... 2>$null` — under
# $ErrorActionPreference=Stop, PowerShell 7 turns schtasks' stderr
# ("task not found") into a terminating NativeCommandError.
# Get-ScheduledTask probes cleanly instead.
$oldTask = Get-ScheduledTask -TaskName $OldTaskName -ErrorAction SilentlyContinue
if ($oldTask) {
    Write-Host "Migrating: removing old scheduled task '$OldTaskName'..."
    Stop-ScheduledTask -TaskName $OldTaskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $OldTaskName -Confirm:$false -ErrorAction SilentlyContinue
}
if ((Test-Path $OldDataDir) -and
    ((-not (Test-Path $NewDataDir)) -or
     (-not (Get-ChildItem -Force $NewDataDir -ErrorAction SilentlyContinue)))) {
    Write-Host "Migrating data: $OldDataDir -> $NewDataDir"
    if (Test-Path $NewDataDir) { Remove-Item -Force $NewDataDir }
    Move-Item $OldDataDir $NewDataDir
}
if (Test-Path $OldInstallDir) {
    Remove-Item -Recurse -Force $OldInstallDir
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

# 1. Preferred: standalone binaries from the latest GitHub release
#    (no Python needed). Falls back to the .py install below.
$ReleaseBase = if ($env:KEYOUNT_RELEASE_BASE) { $env:KEYOUNT_RELEASE_BASE } else { "https://github.com/ChandanShakya/keyount/releases/latest/download" }
$ZipUrl = "$ReleaseBase/keyount-windows-x64.zip"
$ZipPath = Join-Path $env:TEMP "keyount-windows-x64.zip"
$BinaryOk = $false
$CounterExe = Join-Path $InstallDir "keyount.exe"
$TrayExe = Join-Path $InstallDir "keyount-tray.exe"
$CliExe = Join-Path $InstallDir "wordcount.exe"
if ((Test-Path $CounterExe) -and (Test-Path $TrayExe) -and (Test-Path $CliExe)) {
    # Re-run with binaries already in place: skip the download.
    # (Delete the .exe files first to force a fresh download.)
    Write-Host "Binaries already installed; skipping download."
    $BinaryOk = $true
}
try {
    if ($BinaryOk) { throw "skip-download" }
    Write-Host "Downloading standalone binaries from: $ZipUrl"
    if ($PSVersionTable.PSVersion.Major -lt 7) {
        Get-FileWithProgress $ZipUrl $ZipPath
    } else {
        Invoke-WebRequest -Uri $ZipUrl -OutFile $ZipPath -UseBasicParsing
    }
    Expand-Archive -Path $ZipPath -DestinationPath $InstallDir -Force
    $CounterExe = Join-Path $InstallDir "keyount.exe"
    $TrayExe = Join-Path $InstallDir "keyount-tray.exe"
    $CliExe = Join-Path $InstallDir "wordcount.exe"
    if ((Test-Path $CounterExe) -and (Test-Path $TrayExe) -and (Test-Path $CliExe)) {
        $BinaryOk = $true
    } else {
        Write-Host "Downloaded archive is missing expected binaries; falling back to Python install."
    }
} catch {
    if ($_.Exception.Message -ne "skip-download") {
        Write-Host "Binary download failed ($($_.Exception.Message)); falling back to Python install."
    }
} finally {
    Remove-Item -Force $ZipPath -ErrorAction SilentlyContinue
}

if ($BinaryOk) {
    # Drop stale .py files from a previous Python-mode install so
    # only the binaries remain.
    foreach ($stale in @("counter_win.py", "counter_core.py", "wordcount.py", "tray.py")) {
        Remove-Item -Force (Join-Path $InstallDir $stale) -ErrorAction SilentlyContinue
    }
    Write-Host "Installed standalone binaries to $InstallDir (no Python needed)."

    # Logon scheduled tasks (run as you, no admin needed).
    # Cmdlets, not schtasks: schtasks mis-parses task names with
    # spaces and its stderr breaks under ErrorActionPreference=Stop.
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $CurrentSid
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
    Register-ScheduledTask -TaskName $TaskName -Action (New-ScheduledTaskAction -Execute $CounterExe) -Trigger $trigger -Settings $settings -Principal $Principal -Force | Out-Null
    Register-ScheduledTask -TaskName $TrayTaskName -Action (New-ScheduledTaskAction -Execute $TrayExe) -Trigger $trigger -Settings $settings -Principal $Principal -Force | Out-Null
    Write-Host "Scheduled tasks '$TaskName' + '$TrayTaskName' created (run at logon)."

    Start-ScheduledTask -TaskName $TaskName
    Start-ScheduledTask -TaskName $TrayTaskName
    Write-Host "Counter + tray started."

    New-ReportShortcut "& '$CliExe'"

    Write-Host ""
    Write-Host "Verify:"
    Write-Host "  & `"$CliExe`" today"
    Write-Host "  (type a few words first, wait ~2s, run it again — counts move)"
    Write-Host "Pause before passwords:"
    Write-Host "  & `"$CliExe`" pause"
    Write-Host "Data (totals only): $env:USERPROFILE\.local\share\keyount"
    return
}

# 2. Fallback: Python install (needs Python 3.10+ with pythonw)
$pythonw = Get-Command pythonw -ErrorAction SilentlyContinue
if (-not $pythonw) {
    Write-Host "ERROR: binary download failed and pythonw not found." -ForegroundColor Red
    Write-Host "       Either check your connection and re-run, or install"
    Write-Host "       Python 3.10+ from https://www.python.org (tick"
    Write-Host "       'Add python.exe to PATH') and re-run."
    exit 1
}
$pythonwPath = $pythonw.Source
Write-Host "pythonw: $pythonwPath"

# Install files: copy from the repo if present, else download them
# $PSScriptRoot is empty when piped through `irm ... | iex`.
$LocalCounter = $null
$LocalCore = $null
$LocalCli = $null
$LocalTray = $null
if ($PSScriptRoot) {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
    $LocalCounter = Join-Path $RepoRoot "windows\counter_win.py"
    $LocalCore = Join-Path $RepoRoot "src\counter_core.py"
    $LocalCli = Join-Path $RepoRoot "ports\wordcount.py"
    $LocalTray = Join-Path $RepoRoot "windows\tray.py"
}

if ($LocalCounter -and (Test-Path $LocalCounter) -and (Test-Path $LocalCore) -and (Test-Path $LocalCli)) {
    Copy-Item $LocalCounter $InstallDir -Force
    Copy-Item $LocalCore $InstallDir -Force
    Copy-Item $LocalCli $InstallDir -Force
    if ($LocalTray -and (Test-Path $LocalTray)) { Copy-Item $LocalTray $InstallDir -Force }
} else {
    $RawBase = if ($env:KEYOUNT_RAW_BASE) { $env:KEYOUNT_RAW_BASE } else { "https://raw.githubusercontent.com/ChandanShakya/keyount/main" }
    Write-Host "Downloading source files from: $RawBase"
    $Downloads = @(
        @{ Url = "$RawBase/windows/counter_win.py"; Dest = (Join-Path $InstallDir "counter_win.py") },
        @{ Url = "$RawBase/src/counter_core.py";    Dest = (Join-Path $InstallDir "counter_core.py") },
        @{ Url = "$RawBase/ports/wordcount.py";     Dest = (Join-Path $InstallDir "wordcount.py") },
        @{ Url = "$RawBase/windows/tray.py";        Dest = (Join-Path $InstallDir "tray.py") }
    )
    foreach ($d in $Downloads) {
        try {
            Invoke-WebRequest -Uri $d.Url -OutFile $d.Dest -UseBasicParsing
        } catch {
            Write-Host "ERROR: download failed: $($d.Url)" -ForegroundColor Red
            Write-Host "       $($_.Exception.Message)"
            Write-Host "       Check your connection, or clone the repo and run windows\install.ps1 from it."
            exit 1
        }
        if (-not (Test-Path $d.Dest) -or (Get-Item $d.Dest).Length -eq 0) {
            Write-Host "ERROR: download produced an empty file: $($d.Dest)" -ForegroundColor Red
            exit 1
        }
    }
}
Write-Host "Installed to $InstallDir"

# 3. Logon scheduled task (runs as you, no admin needed)
$CounterScript = Join-Path $InstallDir "counter_win.py"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $CurrentSid
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
Register-ScheduledTask -TaskName $TaskName -Action (New-ScheduledTaskAction -Execute $pythonwPath -Argument "`"$CounterScript`"") -Trigger $trigger -Settings $settings -Principal $Principal -Force | Out-Null
Write-Host "Scheduled task '$TaskName' created (runs at logon)."

# Tray task too, but only if its pip deps are importable — in
# Python mode the tray needs pystray + Pillow. Never fail the
# counter install over the tray.
$TrayScript = Join-Path $InstallDir "tray.py"
$TrayReady = $false
if (Test-Path $TrayScript) {
    try {
        & $pythonwPath -c "import pystray, PIL" 2>$null
        if ($LASTEXITCODE -eq 0) { $TrayReady = $true }
    } catch { $TrayReady = $false }
}
if ($TrayReady) {
    Register-ScheduledTask -TaskName $TrayTaskName -Action (New-ScheduledTaskAction -Execute $pythonwPath -Argument "`"$TrayScript`"") -Trigger $trigger -Settings $settings -Principal $Principal -Force | Out-Null
    Start-ScheduledTask -TaskName $TrayTaskName
    Write-Host "Scheduled task '$TrayTaskName' created and started."
} else {
    Write-Host "Tray not started (needs: pip install pystray Pillow, then re-run this installer)."
}

# 4. Start the counter now
Start-ScheduledTask -TaskName $TaskName
Write-Host "Counter started."

New-ReportShortcut "& '$pythonwPath' '$InstallDir\wordcount.py'"

Write-Host ""
Write-Host "Verify:"
Write-Host "  python `"$InstallDir\wordcount.py`" today"
Write-Host "  (type a few words first, wait ~2s, run it again — counts move)"
Write-Host "Pause before passwords:"
Write-Host "  python `"$InstallDir\wordcount.py`" pause"
Write-Host "Data (totals only): $env:USERPROFILE\.local\share\keyount"
