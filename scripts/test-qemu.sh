#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ISO=$(ls -t "$ROOT"/out/*.iso | head -n1)
DISK="$ROOT/work/test-disk.qcow2"
[ -f "$DISK" ] || qemu-img create -f qcow2 "$DISK" 40G
# нужен пакет edk2-ovmf; путь к OVMF может отличаться в зависимости от версии
qemu-system-x86_64 -enable-kvm -m 4G -smp 4 \
  -bios /usr/share/edk2/x64/OVMF.fd \
  -cdrom "$ISO" -boot d \
  -drive file="$DISK",if=virtio \
  -vga virtio -display gtk,gl=on
