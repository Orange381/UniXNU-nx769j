#!/usr/bin/env bash
U=/root/unixnu/UniXNU
echo "=== NativeRamBlock.cpp 400-430 ==="
sed -n '400,432p' "$U/drivers/RamBlock/NativeRamBlock.cpp"
echo "=== ArmCpu.cpp 590-615 ==="
sed -n '590,615p' "$U/drivers/ArmCpu/ArmCpu.cpp"
echo "=== NativeKeyStoreEvents.cpp 95-125 ==="
sed -n '95,125p' "$U/drivers/AppleKeyStoreState/NativeKeyStoreEvents.cpp"