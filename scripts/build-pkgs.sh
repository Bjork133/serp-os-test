#!/usr/bin/env bash
# Сборка пакетов SerpOS в локальный репозиторий repo/x86_64.
# Запускать от ОБЫЧНОГО пользователя. Идемпотентен.
# FORCE=1 — пересобрать всё, даже уже лежащее в репо.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$ROOT/repo/x86_64"
BUILD="$ROOT/work/aur"
mkdir -p "$REPO" "$BUILD"

if (( EUID == 0 )); then
  echo "!! Запусти от обычного пользователя, не через sudo/root." >&2
  exit 1
fi
for tool in makepkg git repo-add; do
  command -v "$tool" >/dev/null || {
    echo "!! Нет $tool: sudo pacman -S --needed base-devel git" >&2; exit 1; }
done

clone_or_update() {
  local pkg="$1" url="$2"
  if [ -d "$BUILD/$pkg/.git" ]; then
    git -C "$BUILD/$pkg" pull --ff-only \
      || { git -C "$BUILD/$pkg" fetch --depth 1 origin
           git -C "$BUILD/$pkg" reset --hard FETCH_HEAD; }
  else
    git clone --depth 1 "$url" "$BUILD/$pkg"
  fi
}

publish() { # $1 = каталог сборки, $2 = имя пакета
  rm -f "$REPO/$2-"*.pkg.tar.zst
  find "$1" -maxdepth 1 -name '*.pkg.tar.zst' ! -name '*-debug-*' \
    -exec cp -f {} "$REPO/" \;
}

in_repo() { compgen -G "$REPO/$1-"*.pkg.tar.zst >/dev/null; }

# Из AUR: calamares (нет в официальных репо!), композиторы и портал umbriel.
# Порядок важен: портал до umbriel. -sfi ставит на хост, чтобы следующий
# makepkg -s видел AUR-зависимость установленной.
for pkg in calamares mangowm-git xdg-desktop-portal-umbriel-git umbriel-git; do
  if [ "${FORCE:-0}" != 1 ] && in_repo "$pkg"; then
    echo "==> [AUR] $pkg уже в репо — пропуск (FORCE=1 для пересборки)"
    continue
  fi
  echo "==> [AUR] $pkg"
  clone_or_update "$pkg" "https://aur.archlinux.org/$pkg.git"
  rm -f "$BUILD/$pkg"/*.pkg.tar.zst
  (cd "$BUILD/$pkg" && makepkg -sfi --noconfirm)
  publish "$BUILD/$pkg" "$pkg"
done

# serpantinum: tagged release из официального репозитория
if [ "${FORCE:-0}" = 1 ] || ! in_repo serpantinum; then
  echo "==> [upstream] serpantinum"
  clone_or_update serpantinum-src "https://github.com/ilyamiro/serpantinum.git"
  SPKG="$BUILD/serpantinum-src/packaging/aur/serpantinum"
  rm -f "$SPKG"/*.pkg.tar.zst
  (cd "$SPKG" && makepkg -sf --noconfirm)
  publish "$SPKG" serpantinum
else
  echo "==> [upstream] serpantinum уже в репо — пропуск"
fi

rm -f "$REPO"/serpos.db* "$REPO"/serpos.files*
repo-add "$REPO/serpos.db.tar.gz" "$REPO"/*.pkg.tar.zst

echo
echo "==> Репозиторий готов: $REPO"
echo "==> Дальше: rm -rf work/mkarchiso && make iso"
