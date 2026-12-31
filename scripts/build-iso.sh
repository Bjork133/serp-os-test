#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/work"
OUT="$ROOT/out"
PROFILE="$WORK/profile"

rm -rf "$PROFILE"; mkdir -p "$WORK" "$OUT"
cp -r /usr/share/archiso/configs/releng "$PROFILE"

# пакеты
cat "$ROOT/overlay/packages.x86_64.extra" >> "$PROFILE/packages.x86_64"

# отдельный build-pacman.conf с нашим репо (в целевую систему не попадёт)
cp "$PROFILE/pacman.conf" "$PROFILE/pacman-serpos.conf"
printf '\n' >> "$PROFILE/pacman-serpos.conf"
sed "s|@REPO_PATH@|$ROOT/repo/x86_64|g" "$ROOT/overlay/pacman.conf.extra" >> "$PROFILE/pacman-serpos.conf"

# overlay
cp -a "$ROOT/overlay/airootfs/." "$PROFILE/airootfs/"
chmod 755 "$PROFILE/airootfs/usr/local/sbin/serp-postinstall"

# брендинг профиля + права на наш скрипт
sed -i \
  -e 's|^iso_name=.*|iso_name="serpos"|' \
  -e "s|^iso_label=.*|iso_label=\"SERPOS_$(date +%y%m)\"|" \
  -e 's|^iso_publisher=.*|iso_publisher="SerpOS"|' \
  -e 's|^iso_application=.*|iso_application="SerpOS Live/Installer"|' \
  -e 's|^install_dir=.*|install_dir="serpos"|' \
  -e 's|^pacman_conf=.*|pacman_conf="pacman-serpos.conf"|' \
  -e 's|^file_permissions=(|file_permissions=(\n  ["/usr/local/sbin/serp-postinstall"]="0:0:755"|' \
  "$PROFILE/profiledef.sh"

sudo mkarchiso -v -w "$WORK/mkarchiso" -o "$OUT" "$PROFILE"
