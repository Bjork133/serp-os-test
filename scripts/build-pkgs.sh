#!/usr/bin/env bash
# Сборка пакетов в локальный репозиторий SerpOS. Запускать от ОБЫЧНОГО пользователя.
# Идемпотентен. Пересобрать всё: FORCE=1.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$ROOT/repo/x86_64"
BUILD="$ROOT/work/aur"
mkdir -p "$REPO" "$BUILD"

# --- проверки хоста ---
if (( EUID == 0 )); then
  echo "!! Запускай от обычного пользователя, не через sudo/root." >&2
  exit 1
fi
for tool in makepkg git repo-add; do
  command -v "$tool" >/dev/null || {
    echo "!! Нет $tool: sudo pacman -S --needed base-devel git" >&2
    exit 1
  }
done
# модули выбора пакетов в calamares собираются только с AppStream-Qt
if ! pacman -Q appstream-qt >/dev/null 2>&1; then
  echo "!! Нужен пакет: sudo pacman -S --needed appstream-qt" >&2
  exit 1
fi

# --- хелперы ---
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

# AUR: calamares (нет в офиц. репо), композиторы, порталы.
# Порядок важен: портал до umbriel. -sfi ставит на хост, чтобы следующий
# makepkg -s видел AUR-зависимость установленной.
for pkg in calamares mangowm-git xdg-desktop-portal-umbriel-git umbriel-git; do
  if [ "${FORCE:-0}" != 1 ] && in_repo "$pkg"; then
    echo "==> [AUR] $pkg уже в репо — пропуск (пересобрать: FORCE=1)"
    continue
  fi
  echo "==> [AUR] $pkg"
  clone_or_update "$pkg" "https://aur.archlinux.org/$pkg.git"
  rm -f "$BUILD/$pkg"/*.pkg.tar.zst
  if [ "$pkg" = calamares ]; then
    # вырезать модули выбора пакетов из списка пропуска
    sed -i -E "s/['\"]packagechooserq?['\"][[:space:]]*//g" "$BUILD/$pkg/PKGBUILD"
    # убить кэш CMake, иначе WITH_APPSTREAM останется выключенным
    rm -rf "$BUILD/$pkg/src" "$BUILD/$pkg/pkg" "$BUILD/$pkg/build"
  fi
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
