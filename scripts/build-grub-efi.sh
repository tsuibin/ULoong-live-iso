#!/usr/bin/env bash
# Build a minimal loongarch64-efi GRUB bootloader with linux/iso9660 support for the live ISO.
set -e
MKI="${MKI:-$HOME/ventoy/buildwork/grub-dest/usr/local/bin/grub-mkimage}"
MOD="${MOD:-$HOME/ventoy/buildwork/grub-dest/usr/local/lib/grub/loongarch64-efi}"
OUT="${OUT:-$HOME/uloong-iso/BOOTLOONGARCH64.EFI}"
"$MKI" -O loongarch64-efi -p /grub --directory "$MOD" -o "$OUT" \
  iso9660 fat part_gpt part_msdos normal configfile linux echo test search
file "$OUT"
