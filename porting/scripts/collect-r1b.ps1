param(
    [string]$Ser = "",
    [string]$Out = "D:\9pios\porting\dumps\text\r1\00-all.txt"
)
$ErrorActionPreference = 'Continue'
$adb = 'C:\platform-tools\adb.exe'

$sh = @'
echo "== A-partitions"
for b in /sys/class/block/sd*; do
  if [ -f "$b/start" ]; then
    n=${b##*/}
    st=$(cat "$b/start" 2>/dev/null)
    sz=$(cat "$b/size" 2>/dev/null)
    blk=$(cat "/sys/class/block/${n%%[0-9]*}/queue/logical_block_size" 2>/dev/null)
    echo "$n start=$st size=$sz bytes=$((sz*${blk:-4096}))"
  fi
done
echo "== A2-disks"
for b in /sys/class/block/sd*; do
  if [ ! -f "$b/start" ]; then
    echo "${b##*/} size=$(cat $b/size) lbs=$(cat $b/queue/logical_block_size 2>/dev/null) pbs=$(cat $b/queue/physical_block_size 2>/dev/null)"
  fi
done
echo "== B-byname"
ls -l /dev/block/by-name/ 2>&1 | head -80
echo "== C-dt-root"
ls /proc/device-tree/ 2>&1
echo "== D-chosen"
for f in /proc/device-tree/chosen/*; do echo "$f"; done
echo "== D2-chosen-str"
for f in /proc/device-tree/chosen/*; do
  case "$f" in *reg|*ranges|*seed) continue;; esac
  printf "%s = " "$f"; tr -d "\000" < "$f" 2>/dev/null | head -c 200; echo
done
echo "== E-input"
cat /proc/bus/input/devices 2>&1
echo "== F-battery"
cat /sys/class/power_supply/battery/uevent 2>&1 | head -40
echo "== F2-usb"
cat /sys/class/power_supply/usb/uevent 2>&1 | head -20
echo "== G-props"
getprop | grep -E "ro.product|ro.build|ro.boot|ro.soc|persist.sys.pcb|ro.cc|ro.vendor.build" 2>&1
echo "== H-firmware"
ls /vendor/firmware_mnt/image 2>&1 | head -60
echo "== I-modem"
cat /sys/devices/soc0/platform_version 2>/dev/null; echo
ls /vendor/firmware_mnt/image/ 2>/dev/null | grep -c . 
echo "== J-cpu"
cat /sys/devices/system/cpu/present 2>&1
cat /sys/devices/system/cpu/cpu0/regs/identification/midr_el1 2>&1
echo "== K-wlan"
ls /sys/class/ieee80211/ 2>&1
echo "== L-uefi-var"
ls -l /sys/firmware/efi 2>&1 | head -20
echo "== M-end"
'@
$sh = $sh -replace "`r`n", "`n"

if ($Ser -ne "") { $a = @('-s', $Ser) } else { $a = @() }
$raw = $sh | & $adb @a shell sh -s 2>&1
$dir = Split-Path $Out -Parent
if (!(Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
[System.IO.File]::WriteAllText($Out, ($raw -join "`n"), (New-Object System.Text.UTF8Encoding($false)))
"wrote $Out  ($($raw.Count) lines)"
