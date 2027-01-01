#!/usr/bin/env bash
# Запуск ISO SerpOS в QEMU. Автопоиск UEFI-прошивки, fallback на legacy BIOS.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ISO=$(ls -t "$ROOT"/out/*.iso | head -n1)
DISK="$ROOT/work/test-disk.qcow2"
[ -f "$DISK" ] || qemu-img create -f qcow2 "$DISK" 40G

# автопоиск OVMF: разные версии edk2-ovmf кладут по-разному
FW_ARGS=()

# вариант 1: монолитная 4M прошивка
for f in /usr/share/edk2/x64/OVMF.4m.fd \
         /usr/share/edk2/x64/OVMF.fd \
         /usr/share/ovmf/x64/OVMF.fd; do
  if [ -f "$f" ]; then
    FW_ARGS=(-bios "$f")
    break
  fi
done

# вариант 2: split-файлы (CODE readonly + VARS writable)
if [ ${#FW_ARGS[@]} -eq 0 ]; then
  CODE=$(ls /usr/share/edk2/x64/OVMF_CODE*.fd 2>/dev/null | head -n1 || true)
  VARS=$(ls /usr/share/edk2/x64/OVMF_VARS*.fd 2>/dev/null | head -n1 || true)
  if [ -n "$CODE" ] && [ -n "$VARS" ]; then
    cp -f "$VARS" "$ROOT/work/OVMF_VARS.fd"
    FW_ARGS=(
      -drive "if=pflash,format=raw,readonly=on,file=$CODE"
      -drive "if=pflash,format=raw,file=$ROOT/work/OVMF_VARS.fd"
    )
  fi
fi

# если ничего не нашли — fallback на legacy BIOS (SeaBIOS), это нормально для теста
if [ ${#FW_ARGS[@]} -eq 0 ]; then
  echo "!! OVMF не найден — запускаю в legacy BIOS режиме. Для UEFI: sudo pacman -S edk2-ovmf" >&2
fi

qemu-system-x86_64 -enable-kvm -m 4G -smp 4 \
  "${FW_ARGS[@]}" \
  -cdrom "$ISO" -boot d \
  -drive file="$DISK",if=virtio \
  -vga virtio -display gtk,gl=on
