#!/usr/bin/env bash
set -eu
D=/root/unixnu/UniXNU-NX769J
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
rm -rf /tmp/gen; cp -a "$S" /tmp/gen; cd /tmp/gen; rm -rf .git
git init -q; git add -A; git -c user.email=a@b -c user.name=a commit -qm base
mkdir -p EXTERNAL_HEADERS/CodeSignature
cat > EXTERNAL_HEADERS/CodeSignature/Entitlements.h <<'EOF'
/*
 * Linux/reference-build shim.
 *
 * Apple's iPhoneOS SDK ships this header as <CodeSignature/Entitlements.h>;
 * the XNU tree only carries the CoreEntitlements copy, and the two files are
 * the same interface. XNU 10063 includes the SDK spelling from
 * bsd/kern/kern_exec.c and bsd/net/necp_client.c, so provide it here rather
 * than rewriting those includes.
 */
#ifndef _CODE_SIGNATURE_ENTITLEMENTS_SHIM_H_
#define _CODE_SIGNATURE_ENTITLEMENTS_SHIM_H_

#include <CoreEntitlements/CoreEntitlements.h>

#endif /* _CODE_SIGNATURE_ENTITLEMENTS_SHIM_H_ */
EOF
git add -A
git diff --cached > "$D/patches/xnu/sdk-entitlements-header-shim.patch"
echo "== 生成的补丁 =="
cat "$D/patches/xnu/sdk-entitlements-header-shim.patch"
echo "sdk-entitlements-header-shim.patch" >> "$D/patches/xnu/series"
echo "series 行数: $(wc -l < $D/patches/xnu/series)"