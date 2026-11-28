#requires -Version 5.1
<#
  NX769J（红魔 9 Pro / SM8650 "pineapple"）UniXNU 步骤 1 只读采集脚本。

  只做三件事：
    1. 读取设备属性、/proc、/sys、/proc/device-tree —— 不写设备。
    2. 把每一项输出落到 porting\dumps\text\<Run>\ 下的独立文件，文件头保留原始命令。
    3. 可选（-IncludeRawPartitions）抓取 vendor_boot/uefi/dtbo/boot 分区镜像到
       porting\dumps\raw\<Run>\，这是读分区内容，不是刷写；但需要 root。

  不做：fastboot、reboot、flash、erase、写 /system、写分区。

  用法（本机只有 Windows PowerShell 5.1，没装 pwsh 7）：
    powershell -File porting\scripts\collect-step1.ps1 -CheckOnly     # 只确认手机连上没，不写文件
    powershell -File porting\scripts\collect-step1.ps1 -Offline       # 只生成命令清单，供人工确认
    powershell -File porting\scripts\collect-step1.ps1 -Run r1        # 只读采集（免 root 部分）
    powershell -File porting\scripts\collect-step1.ps1 -Run r1 -IncludeRawPartitions

  注意：本文件含中文，必须存成 UTF-8 with BOM，否则 PowerShell 5.1 按 GBK 解码会报语法错。

  注意：按移植规则，任何命令执行前需人工确认；本脚本默认不抓分区镜像。
#>
[CmdletBinding()]
param(
    [string]$Run = 'r1',
    [string]$Serial = '',
    [switch]$IncludeRawPartitions,
    [switch]$Offline,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Continue'

$scriptDir  = $PSScriptRoot
$portingDir = Split-Path -Parent $scriptDir
$textDir    = Join-Path $portingDir ('dumps\text\' + $Run)
$rawDir     = Join-Path $portingDir ('dumps\raw\' + $Run)

$adbExe  = 'adb'
$adbArgs = @()
if ($Serial -ne '') { $adbArgs = @('-s', $Serial) }

# ---------------------------------------------------------------------------
# 采集项：Sh 为设备端 sh 命令（单一字符串，整段交给 adb shell）。
# 全部只读；不用单引号，便于在清单里原样回放。
# ---------------------------------------------------------------------------
$items = @(
    [pscustomobject]@{
        File = '01-props.txt'
        Sh   = 'getprop'
    }
    [pscustomobject]@{
        File = '02-identity.txt'
        Sh   = 'for f in serial_number soc_id machine revision family platform_version; do echo -n "$f: "; cat /sys/devices/soc0/$f 2>/dev/null; echo; done; echo "== emmcid"; getprop ro.boot.emmcid; echo "== cmdline"; cat /proc/cmdline'
    }
    [pscustomobject]@{
        File = '03-cpu.txt'
        Sh   = 'echo "== cpuinfo"; cat /proc/cpuinfo; echo "== possible/present"; cat /sys/devices/system/cpu/possible /sys/devices/system/cpu/present; echo "== dt cpus"; for c in /proc/device-tree/cpus/cpu@*; do echo "== $c"; od -An -v -tx4 "$c/reg" 2>/dev/null; cat "$c/compatible" 2>/dev/null; echo; done; echo "== timebase"; od -An -v -tx4 /proc/device-tree/cpus/timebase-frequency 2>/dev/null'
    }
    [pscustomobject]@{
        File = '04-dt-top.txt'
        Sh   = 'ls -l /proc/device-tree; echo "== model"; cat /proc/device-tree/model; echo; echo "== compatible"; cat /proc/device-tree/compatible; echo; echo "== msm-id"; od -An -v -tx4 /proc/device-tree/qcom,msm-id 2>/dev/null; echo "== board-id"; od -An -v -tx4 /proc/device-tree/qcom,board-id 2>/dev/null; echo "== psci"; cat /proc/device-tree/psci/compatible 2>/dev/null; echo; cat /proc/device-tree/psci/method 2>/dev/null; echo'
    }
    [pscustomobject]@{
        File = '05-interrupts.txt'
        Sh   = 'for n in /proc/device-tree/interrupt-controller@* /proc/device-tree/soc@0/interrupt-controller@*; do echo "== $n"; cat "$n/compatible" 2>/dev/null; echo; od -An -v -tx4 "$n/reg" 2>/dev/null; od -An -v -tx4 "$n/redistributor-stride" 2>/dev/null; od -An -v -tx4 "$n/#interrupt-cells" 2>/dev/null; done; echo "== /proc/interrupts"; head -48 /proc/interrupts'
    }
    [pscustomobject]@{
        File = '06-meminfo.txt'
        Sh   = 'cat /proc/meminfo'
    }
    [pscustomobject]@{
        File = '07-iomem.txt'
        Sh   = 'cat /proc/iomem 2>&1; echo "== note: on user builds many ranges read as 00000000 (kptr_restrict)"'
    }
    [pscustomobject]@{
        File = '08-reserved-memory.txt'
        Sh   = 'ls -l /proc/device-tree/reserved-memory/; for n in /proc/device-tree/reserved-memory/*; do echo "== $n"; cat "$n/compatible" 2>/dev/null; echo; echo -n "label: "; cat "$n/label" 2>/dev/null; echo; od -An -v -tx4 "$n/reg" 2>/dev/null; od -An -v -tx4 "$n/size" 2>/dev/null; od -An -v -tx4 "$n/alloc-ranges" 2>/dev/null; done'
    }
    [pscustomobject]@{
        File = '09-partitions.txt'
        Sh   = 'bs=$(cat /sys/class/block/sda/queue/logical_block_size 2>/dev/null); bs=${bs:-4096}; echo "== lba_bytes=$bs"; echo "== by-name"; ls -l /dev/block/by-name/; echo "== sgdisk"; if command -v sgdisk >/dev/null 2>&1; then sgdisk --print /dev/block/sda 2>&1; else echo "sgdisk absent (needs root or not shipped) -> use sysfs section below"; fi; echo "== proc/partitions"; cat /proc/partitions; echo "== sysfs (no root needed)"; for d in /sys/class/block/sda /sys/class/block/sda[0-9]*; do n=$(basename $d); s=$(cat $d/start 2>/dev/null); z=$(cat $d/size 2>/dev/null); [ -n "$z" ] && echo "$n start=$s sectors=$z bytes=$((z*bs))"; done; echo "== block sizes"; blockdev --getss /dev/block/sda 2>&1; blockdev --getpbsz /dev/block/sda 2>&1; blockdev --getsize64 /dev/block/sda 2>&1'
    }
    [pscustomobject]@{
        File = '10-storage.txt'
        Sh   = 'echo "== scsi"; ls /sys/class/scsi_device/; echo "== mounts"; cat /proc/mounts; echo "== blkid"; toybox blkid 2>&1; echo "== df"; df -h 2>&1'
    }
    [pscustomobject]@{
        File = '11-display.txt'
        Sh   = 'for d in /sys/class/drm/*/; do echo "== $d"; cat "$d/status" 2>/dev/null; cat "$d/modes" 2>/dev/null; done; echo "== fb0"; cat /sys/class/graphics/fb0/virtual_size 2>/dev/null'
    }
    [pscustomobject]@{
        File = '12-input.txt'
        Sh   = 'cat /proc/bus/input/devices; echo "== names"; for i in /sys/class/input/input*/name; do echo -n "$i: "; cat "$i"; done'
    }
    [pscustomobject]@{
        File = '13-net-pci.txt'
        Sh   = 'echo "== net"; ls /sys/class/net; echo "== pci"; for p in /sys/bus/pci/devices/*; do echo "== $p"; cat "$p/vendor" "$p/device" "$p/class" 2>/dev/null; done; echo "== wifi props"; getprop | grep -i -E "wifi|wlan|bluetooth"'
    }
    [pscustomobject]@{
        File = '14-power.txt'
        Sh   = 'echo "== spmi"; ls /sys/bus/spmi/devices/ 2>&1; echo "== regulators"; ls /sys/class/regulator/ 2>&1; echo "== power_supply"; for p in /sys/class/power_supply/*; do echo "== $p"; cat "$p/type" "$p/status" 2>/dev/null; done'
    }
    [pscustomobject]@{
        File = '15-firmware.txt'
        Sh   = 'echo "== versions"; getprop | grep -E "version|fingerprint|baseband"; echo "== ro.boot"; getprop | grep -E "^\[ro.boot"; echo "== partitions"; ls -l /dev/block/by-name/ | grep -E "vendor_boot|dtbo|uefi|vbmeta|boot"; echo "== boot_id"; cat /proc/sys/kernel/random/boot_id'
    }
    [pscustomobject]@{
        File = '16-dmesg.txt'
        Sh   = 'if dmesg >/dev/null 2>&1; then dmesg; else echo "dmesg denied (needs root on user builds)"; fi'
    }
)

$rawParts = @('vendor_boot', 'uefi', 'dtbo', 'boot')

# ---------------------------------------------------------------------------
# -Offline：只把命令写出来供人工确认，不接触设备
# ---------------------------------------------------------------------------
if ($Offline) {
    $cmdFile = Join-Path $portingDir ('dumps\collect-step1-' + $Run + '.commands.txt')
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $cmdFile) | Out-Null
    $lines = @(
        '# NX769J 步骤 1 只读采集命令清单'
        "# run     : $Run"
        "# created : $(Get-Date -Format o)"
        '# 全部为只读命令；不含 reboot / fastboot / dd 写分区'
        ''
        'adb devices -l'
        ''
    )
    foreach ($it in $items) {
        $lines += "# -> $($it.File)"
        $lines += "adb shell '$($it.Sh)'"
        $lines += ''
    }
    if ($IncludeRawPartitions) {
        $lines += '# -> 分区镜像（需 root，读分区内容，不写分区）'
        foreach ($p in $rawParts) {
            $lines += "adb shell 'blockdev --getsize64 /dev/block/by-name/$p'"
            $lines += "adb shell 'dd if=/dev/block/by-name/$p of=/sdcard/nx769j-dump/$p.img bs=1048576'"
            $lines += "adb pull /sdcard/nx769j-dump/$p.img `"$rawDir`""
            $lines += ''
        }
    }
    Set-Content -LiteralPath $cmdFile -Value ($lines -join "`r`n") -Encoding utf8
    Write-Host "已写出命令清单（未执行任何命令）：$cmdFile"
    return
}

# ---------------------------------------------------------------------------
# 实际采集
# ---------------------------------------------------------------------------
if (-not (Get-Command $adbExe -ErrorAction SilentlyContinue)) {
    throw 'adb 不在 PATH 中：请安装 platform-tools 并加入 PATH，或用 -Offline 只生成命令清单。'
}

# ---------------------------------------------------------------------------
# -CheckOnly：只确认手机是否连上并列出将要采集的项，不写任何文件
# ---------------------------------------------------------------------------
if ($CheckOnly) {
    $devs = @(& $adbExe devices 2>&1 | Where-Object { $_ -match "`tdevice$" })
    Write-Host "adb 路径: $((Get-Command $adbExe).Source)"
    Write-Host "已连接设备数: $($devs.Count)"
    if ($devs.Count -eq 0) {
        Write-Host '未发现已授权设备：请插线 -> 手机弹窗点“允许”（勾选“一律允许”）-> 重新运行。'
        return
    }
    foreach ($d in $devs) {
        $sn = ($d -split "`t")[0]
        $model = (& $adbExe -s $sn shell getprop ro.product.model 2>&1) -join ''
        $soc = (& $adbExe -s $sn shell getprop ro.soc.model 2>&1) -join ''
        $ver = (& $adbExe -s $sn shell getprop ro.build.version.release 2>&1) -join ''
        Write-Host ("  序列号={0} 型号={1} SoC={2} Android={3}" -f $sn.Trim(), $model.Trim(), $soc.Trim(), $ver.Trim())
    }
    Write-Host ''
    Write-Host "将要采集的 $($items.Count) 项 -> $textDir"
    foreach ($it in $items) { Write-Host "  $($it.File)" }
    return
}
New-Item -ItemType Directory -Force -Path $textDir | Out-Null

$meta = @(
    '# NX769J step-1 read-only collection'
    "# run        : $Run"
    "# started    : $(Get-Date -Format o)"
    "# script     : $PSCommandPath"
    "# adb        : $((& $adbExe version 2>&1) -join ' ')"
    '# devices    :'
    ((& $adbExe devices -l 2>&1) -join "`r`n")
    ''
)
Set-Content -LiteralPath (Join-Path $textDir '00-collection-meta.txt') -Value ($meta -join "`r`n") -Encoding utf8
Write-Host $meta[5]

$failures = New-Object System.Collections.ArrayList

foreach ($it in $items) {
    $body = & $adbExe @adbArgs shell $it.Sh 2>&1
    $text = ($body | Out-String)
    if ($text -match 'not found|Permission denied|No such file') { [void]$failures.Add("$($it.File): $($text.Trim())") }
    $header = @(
        "# file    : $($it.File)"
        "# run     : $Run"
        "# time    : $(Get-Date -Format o)"
        "# command : adb shell $($it.Sh)"
    ) -join "`r`n"
    $content = $header + "`r`n" + ('-' * 72) + "`r`n" + $text
    Set-Content -LiteralPath (Join-Path $textDir $it.File) -Value $content -Encoding utf8
    Write-Host ("wrote {0} ({1} chars)" -f $it.File, $text.Length)
}

# 命令留档：porting.toml 证据项要引用可复现的命令
$cmdLog = @("# 已执行命令（$Run）", '')
foreach ($it in $items) { $cmdLog += "# $($it.File)"; $cmdLog += "adb shell '$($it.Sh)'"; $cmdLog += '' }
Set-Content -LiteralPath (Join-Path $textDir '99-commands.txt') -Value ($cmdLog -join "`r`n") -Encoding utf8

# ---------------------------------------------------------------------------
# 可选：分区镜像（需 root）
# ---------------------------------------------------------------------------
if ($IncludeRawPartitions) {
    Write-Host ''
    Write-Host '!! 抓取分区镜像：读取 /dev/block/by-name 原始内容到 /sdcard 再 adb pull。'
    Write-Host '!! 需要 root（adb root 或 su）。不写分区、不刷新固件。'
    New-Item -ItemType Directory -Force -Path $rawDir | Out-Null
    & $adbExe @adbArgs shell 'mkdir -p /sdcard/nx769j-dump' | Out-Null

    foreach ($p in $rawParts) {
        $probe = & $adbExe @adbArgs shell "ls -l /dev/block/by-name/$p 2>/dev/null"
        if (-not $probe) { Write-Host "skip $p（分区不存在）"; continue }
        $size = & $adbExe @adbArgs shell "blockdev --getsize64 /dev/block/by-name/$p 2>/dev/null"
        Write-Host ("pull {0}  ({1} bytes)" -f $p, $size)
        & $adbExe @adbArgs shell "dd if=/dev/block/by-name/$p of=/sdcard/nx769j-dump/$p.img bs=1048576 2>/dev/null" | Out-Null
        & $adbExe @adbArgs pull "/sdcard/nx769j-dump/$p.img" (Join-Path $rawDir ($p + '.img'))
        & $adbExe @adbArgs shell "rm -f /sdcard/nx769j-dump/$p.img" | Out-Null
    }
    & $adbExe @adbArgs shell 'rmdir /sdcard/nx769j-dump 2>/dev/null' | Out-Null

    $sums = @()
    Get-ChildItem -LiteralPath $rawDir -Filter *.img | ForEach-Object {
        $h = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        $sums += ('{0}  {1}  {2}' -f $h.ToLower(), $_.Length, $_.Name)
    }
    Set-Content -LiteralPath (Join-Path $rawDir 'SHA256SUMS.txt') -Value ($sums -join "`r`n") -Encoding utf8
}

Write-Host ''
if ($failures.Count -gt 0) {
    Write-Host '以下采集项报错（多数需要 root，属预期）：'
    $failures | ForEach-Object { Write-Host "  - $_" }
}
Write-Host "输出目录：$textDir"
if ($IncludeRawPartitions) { Write-Host "镜像目录：$rawDir" }
