param(
    [string]$Src = 'D:\9pios\stock\super.img',
    [string]$Dst = 'D:\9pios\stock\vendor_a.img'
)

$ErrorActionPreference = 'Stop'
$fs = [IO.File]::OpenRead($Src)

function Read-At($stream, $off, $len) {
    $stream.Position = $off
    $b = New-Object byte[] $len
    $n = 0
    while ($n -lt $len) {
        $r = $stream.Read($b, $n, $len - $n)
        if ($r -le 0) { break }
        $n += $r
    }
    return $b
}

# liblp 10.2 header at 12288 (primary metadata slot 0):
#   magic, major, minor, header_size, header_checksum[32], tables_size,
#   tables_checksum[32], then 4 table descriptors {offset, num, entry_size}.
$hdr = Read-At $fs 12288 256
$hs  = [BitConverter]::ToUInt32($hdr, 8)
$po  = [BitConverter]::ToUInt32($hdr, 0x50); $pn = [BitConverter]::ToUInt32($hdr, 0x54); $pe = [BitConverter]::ToUInt32($hdr, 0x58)
$eo  = [BitConverter]::ToUInt32($hdr, 0x5c); $en = [BitConverter]::ToUInt32($hdr, 0x60); $ee = [BitConverter]::ToUInt32($hdr, 0x64)
Write-Host ("header_size={0} partitions={1}x{2} extents={3}x{4}" -f $hs, $pn, $pe, $en, $ee)

$base  = 12288 + $hs
$parts = Read-At $fs ($base + $po) ($pn * $pe)
$exts  = Read-At $fs ($base + $eo) ($en * $ee)

$first = -1
$count = 0
for ($i = 0; $i -lt $pn; $i++) {
    $o = $i * $pe
    $name = [Text.Encoding]::ASCII.GetString($parts, $o, 36).Split([char]0)[0]
    $fe = [BitConverter]::ToUInt32($parts, $o + 40)
    $ne = [BitConverter]::ToUInt32($parts, $o + 44)
    if ($name -eq 'vendor_a') { $first = $fe; $count = $ne }
    Write-Host ("  partition {0,-16} extents={1} first={2}" -f $name, $ne, $fe)
}
if ($first -lt 0) { throw 'vendor_a not found in the LP metadata' }

$out = [IO.File]::Create($Dst)
$bufSize = 8MB
$buf = New-Object byte[] $bufSize
$totalSectors = 0
for ($j = 0; $j -lt $count; $j++) {
    $o = ($first + $j) * $ee
    $num = [BitConverter]::ToUInt64($exts, $o)
    $tt  = [BitConverter]::ToUInt32($exts, $o + 8)
    $td  = [BitConverter]::ToUInt32($exts, $o + 12)
    # LP extents count 512-byte sectors, not logical blocks.
    $byteOff = [int64]$td * 512
    $byteLen = [int64]$num * 512
    Write-Host ("  extent {0}: sectors={1} type={2} offset={3} bytes={4}" -f $j, $num, $tt, $byteOff, $byteLen)
    $fs.Position = $byteOff
    $left = $byteLen
    while ($left -gt 0) {
        $chunk = [int][Math]::Min([int64]$bufSize, $left)
        $r = $fs.Read($buf, 0, $chunk)
        if ($r -le 0) { throw ("short read at {0}" -f $fs.Position) }
        $out.Write($buf, 0, $r)
        $left -= $r
    }
    $totalSectors += $num
}
$out.Close()
$fs.Close()

$size = (Get-Item $Dst).Length
Write-Host ("wrote {0} bytes ({1} sectors)" -f $size, $totalSectors)

$vf = [IO.File]::OpenRead($Dst)
$b0 = New-Object byte[] 4096
[void]$vf.Read($b0, 0, 4096)
$vf.Close()
Write-Host ("first16 : " + (($b0[0..15] | ForEach-Object { $_.ToString('x2') }) -join ' '))
Write-Host ("magic@1024: " + (($b0[1024..1031] | ForEach-Object { $_.ToString('x2') }) -join ' '))
