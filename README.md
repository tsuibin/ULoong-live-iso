# ULoong Resolute Live ISO（loong64）

从 ULoong apt 源（Ubuntu 26.04 LTS / resolute 的 loongarch64 移植）构建的 **Live 启动 ISO**。
可 UEFI 引导进入 ULoong 桌面/命令行环境（live 模式），用于体验、验证硬件兼容性，或作为安装介质的基础。

## 产物

- `ULoong-Resolute-live-loong64.iso` — 225 MB，UEFI (LoongArch64) 可启动
  - sha256 见 `SHA256SUMS`：`ae08d9d7b856ef2dd81deae35f608f5e995a9d566452cfbf5130f27c8741f36b`
- `BOOTLOONGARCH64.EFI` — ISO 使用的 loongarch64-efi GRUB 引导程序（prefix `/grub`）

## ISO 结构

```
EFI/BOOT/BOOTLOONGARCH64.EFI   UEFI 引导（GRUB 2.14，linux/iso9660 模块）
LiveOS/vmlinuz                 Linux 6.6.52 loongarch64 EFI 内核（PE32+）
LiveOS/initrd.img              dracut initramfs（含 dmsquash-live + squashfs/overlay 模块）
LiveOS/squashfs.img            ULoong 基础系统根文件系统（xz，21422 inodes，161 MB）
grub/grub.cfg                  启动菜单（quiet / verbose 两项）
```

El Torito 启动目录指向 `EFI/BOOT/BOOTLOONGARCH64.EFI`（UEFI only；LoongArch 不需要 Legacy BIOS）。

## 构建方式（非 root）

本环境无 root、无 debootstrap/chroot 权限，采用与 ULoong 打包一致的"下载 deb + rpm2cpio/tar 解包"方式：

1. `scripts/build-base-rootfs.py` — 解析 ULoong Packages 索引，按依赖闭包下载 245 个基础包
   （systemd/init/bash/coreutils/apt/libc6 2.43/dbus/netplan/dracut/lvm2 等）并解包成 rootfs。
   实测 `chroot` 内 `cat /etc/os-release` 为 Ubuntu 26.04 LTS、dpkg/apt 可用。
2. 内核：ULoong 源没有 linux-image，复用本机 Loongnix 6.6.52 内核
   （`vmlinuz-...-efi` 是 PE32+ LoongArch EFI 应用；本机 lp64d/new world 与 ULoong 兼容），
   并把对应内核模块（2247 个 .ko）复制进 rootfs 的 `/lib/modules`。
3. `scripts/live-gen-initramfs.sh` — 在 chroot 内用 dracut 生成含 dmsquash-live 的 initramfs。
4. `scripts/build-grub-efi.sh` — 用 GRUB 2.14 的 grub-mkimage 生成 loongarch64-efi 引导程序
   （来自 LoongBoot 工具链，模块集含 linux/iso9660/fat/part_*）。
5. `scripts/build-iso.sh` — mksquashfs 打包根文件系统 + xorriso 组装 ISO（El Torito EFI）。
   ISO 工具由 `dnf download` + `rpm2cpio` 解到 userspace。

## 启动参数

`rd.live.image rd.live.dir=/LiveOS rd.live.squashimg=squashfs.img boot=live`

dracut 的 dmsquash-live 从 `/LiveOS/squashfs.img` 挂载根，用 overlayfs 提供可写层。

## 验证状态

已验证（结构性）：
- ISO El Torito 启动项指向 LoongArch64 EFI 引导程序。
- 内核与 EFI 均为 PE32+ LoongArch 64-bit；initrd 为 gzip cpio，内含 dmsquash-live generator、
  dmsquash-live-root、squashfs.ko、overlay.ko 及 live mount hooks。
- squashfs 为合法 SQUASHFS 4:0（xz 压缩），解包为 Ubuntu 26.04 base。
- base rootfs 在 chroot 内可运行（dpkg/apt/os-release 正常）。

未验证：
- **真实 UEFI 启动**：本机无 QEMU loongarch64 与 OVMF 固件，未做引导实测。
- **图形会话/安装落盘**：base 系统未装桌面环境与图形安装器（calamares 在 ULoong 源里没有），
  当前是命令行 live 环境，不含"一键安装到硬盘"逻辑。

## 相关

- ULoong 源：`https://uloong.loongfans.cn/uloong/`（dists/resolute，Ubuntu 26.04 loong64 移植）
- LoongBoot：`https://github.com/tsuibin/LoongBoot`（提供 loongarch64 GRUB 工具链）
- 知识库：`https://github.com/tsuibin/loongarch-kb`
