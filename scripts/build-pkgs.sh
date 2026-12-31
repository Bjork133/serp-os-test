#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$ROOT/repo/x86_64"
BUILD="$ROOT/work/aur"
mkdir -p "$REPO" "$BUILD"

# 1. quickshell — первым, ставим на хост, чтобы serpantinum собрался.
#    Если quickshell уже есть в официальных репо — этот шаг можно пропустить.
[ -d "$BUILD/quickshell" ] || git clone --depth 1 https://aur.archlinux.org/quickshell.git "$BUILD/quickshell"
(cd "$BUILD/quickshell" && makepkg -sfi --noconfirm)
cp -f "$BUILD"/quickshell/*.pkg.tar.zst "$REPO/"

# 2. Композиторы из AUR (TODO: проверь точные имена: paru -Ss mango / umbriel)
for pkg in mangowc umbriel; do
  [ -d "$BUILD/$pkg" ] || git clone --depth 1 "https://aur.archlinux.org/$pkg.git" "$BUILD/$pkg"
  (cd "$BUILD/$pkg" && makepkg -sf --noconfirm)
  cp -f "$BUILD/$pkg"/*.pkg.tar.zst "$REPO/"
done

# 3. serpantinum — из официального репозитория (tagged release)
[ -d "$BUILD/serpantinum-src" ] || git clone --depth 1 https://github.com/ilyamiro/serpantinum.git "$BUILD/serpantinum-src"
(cd "$BUILD/serpantinum-src/packaging/aur/serpantinum" && makepkg -sf --noconfirm)
cp -f "$BUILD"/serpantinum-src/packaging/aur/serpantinum/*.pkg.tar.zst "$REPO/"

repo-add "$REPO/serpos.db.tar.gz" "$REPO"/*.pkg.tar.zst
echo "==> Репозиторий готов: $REPO"
