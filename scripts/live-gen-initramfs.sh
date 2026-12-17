#!/usr/bin/env bash
ROOT=/home/username/uloong-chroot/live-rootfs
KVER=6.6.52-1.13.lns23.loongarch64
mount -t proc proc "$ROOT/proc" 2>/dev/null || true
mount --bind /dev "$ROOT/dev" 2>/dev/null || true
chroot "$ROOT" /bin/bash -c '
set -e
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
echo "=== dracut initramfs for live squashfs ==="
KVER='"$KVER"'
dracut --force \
  --kver "$KVER" \
  --add "dmsquash-live" \
  /boot/initrd.live.img "$KVER" 2>&1 | tail -20
ls -la /boot/initrd.live.img
'
