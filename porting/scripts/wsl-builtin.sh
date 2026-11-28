#!/usr/bin/env bash
cat > /tmp/b.c <<'EOF'
int a = __builtin_xnu_types_compatible(int, int);
int b = __builtin_xnu_types_compatible(int, void);
EOF
for cc in /opt/unixnu-linux/bin/clang /usr/lib/llvm-18/bin/clang; do
  echo "--- $cc"
  $cc -c -o /tmp/b.o /tmp/b.c 2>&1 | head -3 && echo "  编译通过"
done
echo
echo "== setup-toolchain 补丁名 =="
ls /root/unixnu/UniXNU/scripts/linux/ | head -20