#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
cp configs/nx769j_defconfig /tmp/defconfig.before
sed -i 's/^CONFIG_XNU_OWNER_DATA_MOUNT=y$/# CONFIG_XNU_OWNER_DATA_MOUNT is not set/' configs/nx769j_defconfig
echo "=== diff ==="
diff -u /tmp/defconfig.before configs/nx769j_defconfig
echo "=== ipsw status ==="
ls -l /root/ipsw/ 2>/dev/null
cd /root/unixnu/UniXNU || exit 1
rm -f out/nx769j/ipados-17.7.11-21H461/nx769j/.config
./unixnu defconfig nx769j_defconfig -D ../UniXNU-NX769J 2>&1 | tail -3
grep -n "OWNER_DATA" out/nx769j/ipados-17.7.11-21H461/nx769j/.config