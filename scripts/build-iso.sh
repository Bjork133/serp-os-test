#!/usr/bin/env bash
# Сборка ISO SerpOS: releng-профиль + overlay + обои из walls/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/work"
OUT="$ROOT/out"
PROFILE="$WORK/profile"

# --- проверки ---
if ! command -v mkarchiso >/dev/null 2>&1 || [ ! -d /usr/share/archiso/configs/releng ]; then
  echo "!! Нужен пакет archiso: sudo pacman -S --needed archiso" >&2
  exit 1
fi
if ! compgen -G "$ROOT/repo/x86_64/serpos.db*" >/dev/null; then
  echo "!! Локальный репозиторий пуст. Сначала: make pkgs" >&2
  exit 1
fi

rm -rf "$PROFILE"; mkdir -p "$WORK" "$OUT"
cp -r /usr/share/archiso/configs/releng "$PROFILE"

# --- пакеты ---
cat "$ROOT/overlay/packages.x86_64.extra" >> "$PROFILE/packages.x86_64"

# --- отдельный build-pacman.conf с нашим репо (в целевую систему не попадёт) ---
cp "$PROFILE/pacman.conf" "$PROFILE/pacman-serpos.conf"
printf '\n' >> "$PROFILE/pacman-serpos.conf"
sed "s|@REPO_PATH@|$ROOT/repo/x86_64|g" "$ROOT/overlay/pacman.conf.extra" >> "$PROFILE/pacman-serpos.conf"

# --- overlay ---
cp -a "$ROOT/overlay/airootfs/." "$PROFILE/airootfs/"
chmod 755 "$PROFILE/airootfs/usr/local/sbin/serp-postinstall"

# --- обои: walls/ в корне проекта -> /usr/share/backgrounds/serpos в образе ---
WALLS_DST="$PROFILE/airootfs/usr/share/backgrounds/serpos"
mkdir -p "$WALLS_DST"
if compgen -G "$ROOT/walls/*" >/dev/null; then
  cp -a "$ROOT/walls/." "$WALLS_DST/"
  echo "==> Обои: $(find "$WALLS_DST" -type f | wc -l) файл(ов) -> /usr/share/backgrounds/serpos"
else
  echo "!! walls/ пуст или отсутствует — обои в образ не попадут" >&2
fi

# --- брендинг профиля + права на postinstall ---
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
