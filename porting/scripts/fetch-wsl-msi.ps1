#requires -Version 5.1
<#
  分块并行下载 WSL 安装包（GitHub 直连单线程只有 ~0.02MB/s，国内几乎不可用；
  多连接可以把总带宽拉到 1-2MB/s）。

  目标文件：wsl.3.0.5.0.x64.msi
  官方大小：367788032 字节
  官方 SHA256：2313efc5873e3f8552f42e77f950fabd913c0289078fa89d2100f3421a525eaa
  （大小与哈希取自 GitHub API: /repos/microsoft/WSL/releases/latest 的 assets[].size / digest，
    写入时间 2026-11-21，下载后必须校验，校验不过就删掉重下。）

  用法：
    powershell -File porting\scripts\fetch-wsl-msi.ps1
    powershell -File porting\scripts\fetch-wsl-msi.ps1 -Connections 48

  说明：只下载到 D:\9pios\downloads\wsl\，不安装、不改系统。
#>
[CmdletBinding()]
param(
    [string]$Url  = 'https://github.com/microsoft/WSL/releases/download/3.0.5/wsl.3.0.5.0.x64.msi',
    [string]$Out  = 'D:\9pios\downloads\wsl\wsl.3.0.5.0.x64.msi',
    [int]$Connections = 32,
    [long]$ExpectedSize = 367788032,
    [string]$ExpectedSha256 = '2313efc5873e3f8552f42e77f950fabd913c0289078fa89d2100f3421a525eaa'
)

$ErrorActionPreference = 'Continue'
$outDir  = Split-Path -Parent $Out
$partDir = Join-Path $outDir 'parts'
New-Item -ItemType Directory -Force -Path $outDir, $partDir | Out-Null

function Log($msg) {
    $line = '[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $msg
    Write-Host $line
    Add-Content -LiteralPath (Join-Path $outDir 'fetch.log') -Value $line -Encoding utf8
}

Log "target : $Out"
Log "expect : $ExpectedSize bytes  sha256=$ExpectedSha256"
Log "conns  : $Connections"

if ((Test-Path $Out) -and ((Get-Item $Out).Length -eq $ExpectedSize)) {
    $h = (Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLower()
    if ($h -eq $ExpectedSha256) { Log "already complete, hash OK"; return }
    Log "existing file size matches but hash mismatch -> redownload"
    Remove-Item $Out -Force
}

# 分块：按 1MB 对齐，避免最后一块过小
$chunk = [math]::Ceiling($ExpectedSize / $Connections / 1MB) * 1MB
$ranges = @()
for ($s = 0; $s -lt $ExpectedSize; $s += $chunk) {
    $e = [math]::Min($s + $chunk - 1, $ExpectedSize - 1)
    $ranges += [pscustomobject]@{ Id = $ranges.Count; Start = [long]$s; End = [long]$e; File = (Join-Path $partDir ('part{0:D3}' -f $ranges.Count)) }
}
Log ("chunks : {0} x {1} MB" -f $ranges.Count, [math]::Round($chunk/1MB,1))

function Get-Part($r) {
    $want = $r.End - $r.Start + 1
    if ((Test-Path $r.File) -and ((Get-Item $r.File).Length -eq $want)) { return $true }
    Remove-Item $r.File -Force -ErrorAction SilentlyContinue
    & curl.exe -s -L --retry 3 --retry-delay 2 --max-time 900 -r "$($r.Start)-$($r.End)" -o $r.File $Url
    return ((Test-Path $r.File) -and ((Get-Item $r.File).Length -eq $want))
}

$sw = [Diagnostics.Stopwatch]::StartNew()
$pending = $ranges
$round = 0
while ($pending.Count -gt 0 -and $round -lt 4) {
    $round++
    Log "round $round : $($pending.Count) chunk(s) to fetch"
    $procs = @()
    foreach ($r in $pending) {
        $procs += Start-Process -FilePath 'powershell.exe' -ArgumentList @(
            '-NoProfile','-Command',
            "& curl.exe -s -L --retry 2 --retry-delay 2 --max-time 900 -r '$($r.Start)-$($r.End)' -o '$($r.File)' '$Url'"
        ) -NoNewWindow -PassThru
    }
    $procs | Wait-Process -Timeout 1200 -ErrorAction SilentlyContinue
    $procs | ForEach-Object { if (-not $_.HasExited) { try { $_.Kill() } catch {} } }
    $pending = @($ranges | Where-Object { -not ((Test-Path $_.File) -and ((Get-Item $_.File).Length -eq ($_.End - $_.Start + 1))) })
    $done = (Get-ChildItem $partDir -File | Measure-Object -Sum Length).Sum
    Log ("progress: {0:N1} / {1:N1} MB  ({2:N1} MB/s elapsed)" -f ($done/1MB), ($ExpectedSize/1MB), ($done/1MB/$sw.Elapsed.TotalSeconds))
}

if ($pending.Count -gt 0) {
    Log "FAILED: $($pending.Count) chunk(s) still missing: $($pending.Id -join ',')"
    exit 1
}

Log "concatenating"
$fs = [System.IO.File]::Create($Out)
try {
    for ($i = 0; $i -lt $ranges.Count; $i++) {
        $in = [System.IO.File]::OpenRead($ranges[$i].File)
        try { $in.CopyTo($fs) } finally { $in.Dispose() }
    }
} finally { $fs.Dispose() }

$len = (Get-Item $Out).Length
Log "size   : $len (expected $ExpectedSize)"
if ($len -ne $ExpectedSize) { Log "FAILED: size mismatch"; exit 1 }
$hash = (Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLower()
Log "sha256 : $hash"
if ($hash -ne $ExpectedSha256) { Log "FAILED: hash mismatch -- do not install"; exit 1 }
Log ("OK: verified in {0:N1} min" -f ($sw.Elapsed.TotalMinutes))
Remove-Item $partDir -Recurse -Force -ErrorAction SilentlyContinue
