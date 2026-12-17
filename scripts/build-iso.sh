#!/usr/bin/env bash
# Assemble the ULoong Resolute loong64 Live ISO from prepared components.
# Prerequisites (see README):
#   - base rootfs at $BASE  (build via build-base-rootfs.py)
#   - kernel vmlinuz (EFI PE32+) for $KVER with modules in rootfs
#   - initrd.live.img (dracut dmsquash-live) in $BASE/boot
#   - xorriso + mksquashfs (dnf download + rpm2cpio to $TOOLS)
set -e
BASE="${BASE:-$HOME/uloong-chroot/live-rootfs}"
TOOLS="${TOOLS:-$HOME/uloong-chroot/isotools}"
OUT="${OUT:-$HOME/uloong-iso}"
KVER="${KVER:-6.6.52-1.13.lns23.loongarch64}"
ISO="$OUT/ULoong-Resolute-live-loong64.iso"
WORK="$OUT/iso-tree"

export LD_LIBRARY_PATH="$TOOLS/usr/lib64:$TOOLS/usr/lib"

echo "=== 1. prepare ISO tree ==="
rm -rf "$WORK"; mkdir -p "$WORK/EFI/BOOT" "$WORK/LiveOS" "$WORK/grub"

# UEFI bootloader: minimal GRUB built for loongarch64-efi (from LoongBoot toolchain)
cp "$OUT/BOOTLOONGARCH64.EFI" "$WORK/EFI/BOOT/BOOTLOONGARCH64.EFI"

# kernel (EFI PE32+) + initrd + squashfs
cp /boot/vmlinuz-${KVER}-efi "$WORK/LiveOS/vmlinuz"
cp "$BASE/boot/initrd.live.img" "$WORK/LiveOS/initrd.img"
"$TOOLS/usr/sbin/mksquashfs" "$BASE" "$WORK/LiveOS/squashfs.img" \
  -noappend -comp xz -b 1M -e boot/initrd.live.img >/dev/null

# grub config: dracut dmsquash-live defaults (LiveOS/squashfs.img)
cat > "$WORK/grub/grub.cfg" <<'CFG'
set timeout=10
set default=0
menuentry "ULoong Resolute 26.04 (Live)" {
    set root='(cd)'
    linux /LiveOS/vmlinuz rd.live.image rd.live.dir=/LiveOS rd.live.squashimg=squashfs.img boot=live console=tty0 quiet
    initrd /LiveOS/initrd.img
}
menuentry "ULoong Resolute 26.04 (Live, verbose)" {
    set root='(cd)'
    linux /LiveOS/vmlinuz rd.live.image rd.live.dir=/LiveOS rd.live.squashimg=squashfs.img boot=live console=tty0
    initrd /LiveOS/initrd.img
}
CFG

echo "=== 2. build ISO (El Torito EFI) ==="
"$TOOLS/usr/bin/xorriso" -as mkisofs -o "$ISO" -V ULOONG_LIVE -J -r \
  -eltorito-alt-boot -e EFI/BOOT/BOOTLOONGARCH64.EFI -no-emul-boot \
  "$WORK" >/dev/null 2>&1

echo "=== 3. verify ==="
sha256sum "$ISO" | tee "$OUT/SHA256SUMS"
"$TOOLS/usr/bin/xorriso" -indev "$ISO" -report_el_torito as_mkisofs 2>&1 | grep '^-e'
ls -lh "$ISO"
