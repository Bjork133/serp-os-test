#!/usr/bin/env python3
# bootstrap_serpos.py — создаёт ~/Projects/serpOS целиком, git init + commit.
# Запуск:  python3 bootstrap_serpos.py           (только локальный репозиторий)
#          python3 bootstrap_serpos.py --github  (плюс gh repo create + push)
import shutil, subprocess, sys
from pathlib import Path

ROOT = Path.home() / "Projects" / "serpOS"

FILES = {
".gitignore": r'''
work/
out/
repo/x86_64/*
!repo/x86_64/.gitkeep
*.log
''',

"Makefile": r'''
.PHONY: pkgs iso test clean
pkgs:  ; ./scripts/build-pkgs.sh
iso:   ; ./scripts/build-iso.sh
test:  ; ./scripts/test-qemu.sh
clean: ; rm -rf work out
''',

"README.md": r'''
# SerpOS

Дистрибутив на базе Arch Linux с Wayland-оболочкой Serpantinum и установщиком Calamares.
Загрузка с флешки -> Calamares на весь экран (cage) -> выбор композитора
(Hyprland / Niri / Sway / Mango / Umbriel) -> разметка -> установка ->
SDDM (material-you) -> выбранный композитор + Serpantinum из коробки.

## Быстрый старт
    make pkgs   # собрать AUR-пакеты в repo/x86_64 (от обычного пользователя)
    make iso    # собрать ISO в out/ (спросит sudo для mkarchiso)
    make test   # запуск ISO в QEMU (UEFI, нужен edk2-ovmf)

## Структура
- overlay/       — наложение на профиль archiso releng
- scripts/       — сборка пакетов, ISO, тест в QEMU
- repo/x86_64/   — локальный репозиторий pacman (не в git)
- work/, out/    — временные файлы и готовые ISO (не в git)

## TODO перед первым релизом
- [ ] сверить имена AUR-пакетов mango/umbriel (paru -Ss)
- [ ] сверить пути в /usr/share/serpantinum: config/, systemd-юниты, .desktop-сессии
- [ ] добавить PNG в branding/serpos: logo, icon, welcome, shot-* (скриншоты оболочки)
- [ ] захостить repo/x86_64 (GitHub Pages) и включить [serpos] в целевой системе
''',

"scripts/build-pkgs.sh": r'''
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
''',

"scripts/build-iso.sh": r'''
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
''',

"scripts/test-qemu.sh": r'''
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
''',

"overlay/packages.x86_64.extra": r'''
# --- SerpOS: композиторы (все пять — выбор в установщике) ---
hyprland
niri
sway
mangowc
umbriel
# --- оболочка ---
serpantinum
quickshell
# --- установщик и live-сессия ---
calamares
cage
# --- графика/логин ---
sddm
qt6-declarative
qt6-svg
qt6ct
weston
adw-gtk3
adwaita-icon-theme
ttf-iosevka-nerd
noto-fonts
# --- окружение ---
kitty
cava
fastfetch
jq
pipewire
pipewire-pulse
wireplumber
networkmanager
bluez
bluez-utils
xdg-desktop-portal
xdg-desktop-portal-gtk
xdg-desktop-portal-hyprland
xdg-desktop-portal-wlr
xorg-xwayland
# --- загрузчик целевой системы ---
grub
efibootmgr
os-prober
''',

"overlay/pacman.conf.extra": r'''
[serpos]
SigLevel = Optional TrustAll
Server = file://@REPO_PATH@
''',

"overlay/airootfs/etc/mkinitcpio.conf": r'''
# Для УСТАНОВЛЕННОЙ системы (без archiso-хуков!)
HOOKS=(base udev autodetect microcode modconf kms keyboard keymap consolefont block filesystems fsck)
''',

"overlay/airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf": r'''
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin root --noclear %I $TERM
''',

"overlay/airootfs/root/.zprofile": r'''
if [ "$(tty)" = "/dev/tty1" ] && [ -z "$WAYLAND_DISPLAY" ]; then
    exec cage -- env QT_QPA_PLATFORM=wayland WLR_RENDERER_ALLOW_SOFTWARE=1 calamares -d
fi
''',

"overlay/airootfs/etc/calamares/settings.conf": r'''
modules-search: [ local, /usr/lib/calamares/modules ]

instances:
- id:       compositor
  module:   packagechooser
  config:   packagechooser_compositor.conf
- id:       serpantinum
  module:   shellprocess
  config:   shellprocess_serpantinum.conf

sequence:
- show:
  - welcome
  - locale
  - keyboard
  - packagechooser@compositor
  - partition
  - users
  - hostname
  - summary
- exec:
  - partition
  - mount
  - unpackfs
  - machineid
  - fstab
  - locale
  - keyboard
  - localecfg
  - initcpio
  - users
  - displaymanager
  - networkcfg
  - hwclock
  - services-systemd
  - shellprocess@serpantinum
  - bootloader
  - umount
- show:
  - finished

branding: serpos
prompt-install: false
dont-chroot: false
''',

"overlay/airootfs/etc/calamares/modules/packagechooser_compositor.conf": r'''
---
packagechooserId: compositor
mode: required
method: legacy
defaultId: hyprland
labels:
  step: "Композитор"
  title: "Выбери Wayland-композитор — Serpantinum будет работать поверх него"
packages:
  - id: hyprland
    name: "Hyprland"
    description: "Динамический тайлинг, плавные анимации. Рекомендуется."
    screenshot: "shot-hyprland.png"
  - id: niri
    name: "Niri"
    description: "Скроллящийся тайлинг: лента колонок."
    screenshot: "shot-niri.png"
  - id: sway
    name: "Sway"
    description: "Классический i3-подобный тайлинг. Максимальная стабильность."
    screenshot: "shot-sway.png"
  - id: mango
    name: "Mango"
    description: "Лёгкий dwl-подобный композитор с тегами."
    screenshot: "shot-mango.png"
  - id: umbriel
    name: "Umbriel"
    description: "Минимализм для ценителей простоты."
    screenshot: "shot-umbriel.png"
''',

"overlay/airootfs/etc/calamares/modules/shellprocess_serpantinum.conf": r'''
---
dontChroot: false
timeout: 600
script:
  - command: "/usr/local/sbin/serp-postinstall @@{packagechooser_compositor}@@ @@{username}@@"
''',

"overlay/airootfs/etc/calamares/modules/unpackfs.conf": r'''
unpack:
  - source: "/run/archiso/airootfs"
    sourcefs: "squashfs"
    destination: ""
''',

"overlay/airootfs/etc/calamares/modules/welcome.conf": r'''
requirements:
  requiredStorage: 15
  requiredRam: 2.0
  check: [ storage, ram, power, root ]
  required: [ storage, ram, root ]
''',

"overlay/airootfs/etc/calamares/modules/partition.conf": r'''
efiSystemPartition: "/boot"
defaultFileSystemType: "ext4"
availableFileSystemTypes: [ "ext4", "btrfs", "xfs" ]
''',

"overlay/airootfs/etc/calamares/modules/users.conf": r'''
defaultGroups: [ wheel, video, audio, input, storage, lp, network, optical ]
sudoersGroup: wheel
setRootPassword: false
doReusePassword: true
''',

"overlay/airootfs/etc/calamares/modules/displaymanager.conf": r'''
displaymanagers: [ sddm ]
''',

"overlay/airootfs/etc/calamares/modules/services-systemd.conf": r'''
services:
  - name: NetworkManager
    mandatory: true
  - name: bluetooth
    mandatory: false
targets:
  - name: graphical
    mandatory: true
''',

"overlay/airootfs/etc/calamares/modules/bootloader.conf": r'''
efiBootLoader: "grub"
kernel: "/boot/vmlinuz-linux"
img: "/boot/initramfs-linux.img"
fallback: "/boot/initramfs-linux-fallback.img"
timeout: "5"
grubInstall: "grub-install"
grubMkconfig: "grub-mkconfig"
grubCfg: "/boot/grub/grub.cfg"
efiBootloaderId: "serpos"
''',

"overlay/airootfs/etc/calamares/modules/finished.conf": r'''
restartNowEnabled: true
restartNowChecked: true
restartNowCommand: "shutdown -r now"
''',

"overlay/airootfs/usr/local/sbin/serp-postinstall": r'''
#!/bin/bash
# Настройка SerpOS после unpackfs. Запускается в chroot целевой системы.
set -euo pipefail
comp="${1:?compositor id required}"
user="${2:?username required}"

share=/usr/share/serpantinum
home=$(getent passwd "$user" | cut -d: -f6)
cfg="$home/.config"
mkdir -p "$cfg"

# 1. Конфиг выбранного композитора (TODO: сверь имена каталогов: ls $share/config)
case "$comp" in
  hyprland) compdir="hyprland" ;;
  niri)     compdir="niri" ;;
  sway)     compdir="sway" ;;
  mango)    compdir="mango" ;;
  umbriel)  compdir="umbriel" ;;
  *) echo "Unknown compositor: $comp"; exit 1 ;;
esac
cp -a "$share/config/$compdir/." "$cfg/"

# 2. Kitty, Cava, Fastfetch
for app in kitty cava fastfetch; do
  [ -d "$share/config/$app" ] && cp -a "$share/config/$app" "$cfg/"
done

# 3. Обои
wallpapers="$home/Pictures/wallpapers"
mkdir -p "$wallpapers"
cp -a "$share/wallpapers/." "$wallpapers/" 2>/dev/null || true

# 4. settings.json (merge из документации)
settings="$cfg/serpantinum/settings.json"
mkdir -p "$cfg/serpantinum"
[ -s "$settings" ] || echo '{}' > "$settings"
jq -s --arg wp "$wallpapers" '(.[0] * .[1]) * {wallpaperDir: $wp}' \
  "$share/config/serpantinum/settings.json" "$settings" > "$settings.tmp" \
  && mv "$settings.tmp" "$settings"

# 5. Qt
mkdir -p "$cfg/qt6ct" "$cfg/environment.d"
[ -f "$cfg/qt6ct/qt6ct.conf" ] || printf '[Appearance]\nicon_theme=Adwaita\n' > "$cfg/qt6ct/qt6ct.conf"
printf 'QT_QPA_PLATFORMTHEME=qt6ct\n' > "$cfg/environment.d/serpantinum-qt.conf"

# 6. SDDM: material-you + Wayland greeter
mkdir -p /etc/sddm.conf.d
cat > /etc/sddm.conf.d/10-material-you.conf <<'CONF'
[Theme]
Current=material-you
ThemeDir=/usr/share/sddm/themes

[General]
DisplayServer=wayland
InputMethod=

[Wayland]
CompositorCommand=weston --shell=kiosk
CONF

# 7. Дефолтная сессия = выбранный композитор
session="${comp}.desktop"
[ -f "/usr/share/wayland-sessions/$session" ] || session=$(ls /usr/share/wayland-sessions | grep -i "$comp" | head -n1)
mkdir -p /var/lib/sddm
cat > /var/lib/sddm/state.conf <<STATE
[Last]
Session=$session
User=$user
STATE

# 8. Сервисы (TODO: сверь имена юнитов)
systemctl enable sddm NetworkManager bluetooth
for unit in $(ls /usr/lib/systemd/system 2>/dev/null | grep -i '^serpantinum' || true); do
  systemctl enable "$unit"
done
for unit in $(ls /usr/lib/systemd/user 2>/dev/null | grep -i serpantinum || true); do
  systemctl --global enable "$unit"
done

# 9. Права
chown -R "$user:" "$cfg" "$home/Pictures"

# 10. Уборка live-артефактов
rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf
rm -f /root/.zprofile
pacman -Rns --noconfirm calamares cage 2>/dev/null || true
rm -rf /etc/calamares /usr/share/calamares
# страховка: вычистить build-репо с file://, если он просочился в целевую систему
sed -i '/^\[serpos\]/,+2d' /etc/pacman.conf
# онлайн-репо включишь после хостинга (GitHub Pages и т.п.)
rm -f /usr/local/sbin/serp-postinstall
exit 0
''',

"overlay/airootfs/usr/share/calamares/branding/serpos/branding.desc": r'''
---
componentName: serpos
welcomeStyleCalamares: true
strings:
  productName: "SerpOS"
  shortProductName: "SerpOS"
  version: "0.1"
  shortVersion: "0.1"
  versionedName: "SerpOS 0.1"
  shortVersionedName: "SerpOS 0.1"
  bootloaderEntryName: "SerpOS"
images:
  productLogo: "logo.png"
  productIcon: "icon.png"
  productWelcome: "welcome.png"
slideshow: "show.qml"
slideshowAPI: 2
style:
  SidebarBackground: "#1C1B1F"
  SidebarText: "#E6E1E5"
  SidebarTextCurrent: "#D0BCFF"
  SidebarBackgroundCurrent: "#4A4458"
''',

"overlay/airootfs/usr/share/calamares/branding/serpos/stylesheet.qss": r'''
QWidget { background: #1C1B1F; color: #E6E1E5; font-family: "Iosevka Nerd Font"; }
QPushButton { background: #4A4458; color: #E6E1E5; border-radius: 12px; padding: 8px 18px; }
QPushButton:hover { background: #D0BCFF; color: #1C1B1F; }
QLineEdit, QComboBox, QSpinBox { background: #2B2930; border: 1px solid #4A4458; border-radius: 8px; padding: 4px; }
QProgressBar { border-radius: 6px; background: #2B2930; }
QProgressBar::chunk { background: #D0BCFF; border-radius: 6px; }
''',

"overlay/airootfs/usr/share/calamares/branding/serpos/show.qml": r'''
import QtQuick 2.15
Item {
    anchors.fill: parent
    Image { source: "welcome.png"; anchors.centerIn: parent; fillMode: Image.PreserveAspectFit }
    Text {
        anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
        anchors.margins: 24
        color: "#D0BCFF"; font.pixelSize: 20
        text: "Serpantinum сплетает твою систему…"
    }
}
''',
}

EXEC = {
    "scripts/build-pkgs.sh",
    "scripts/build-iso.sh",
    "scripts/test-qemu.sh",
    "overlay/airootfs/usr/local/sbin/serp-postinstall",
}

def run(*cmd):
    subprocess.run(cmd, cwd=ROOT, check=True)

def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    for rel, content in FILES.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content.lstrip("\n"), encoding="utf-8")
        if rel in EXEC:
            p.chmod(0o755)
    keep = ROOT / "repo/x86_64/.gitkeep"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.touch()
    print(f"==> Создано файлов: {len(FILES)} (+ .gitkeep) в {ROOT}")

    if not (ROOT / ".git").exists():
        run("git", "init")
        run("git", "symbolic-ref", "HEAD", "refs/heads/main")
    run("git", "add", "-A")
    r = subprocess.run(
        ["git", "commit", "-m", "serpOS: initial scaffold (archiso + calamares + serpantinum)"],
        cwd=ROOT, capture_output=True, text=True)
    out = r.stdout + r.stderr
    if r.returncode == 0:
        print("==> Коммит создан")
    elif "nothing to commit" in out:
        print("==> Изменений нет — коммит уже актуален")
    else:
        print("!! Коммит не создан. Настрой git и перезапусти скрипт:")
        print('   git config --global user.name "Твоё Имя"')
        print('   git config --global user.email "you@example.com"')
        print(out)
        return

    if "--github" in sys.argv:
        if shutil.which("gh") is None:
            print("!! gh не найден: sudo pacman -S github-cli && gh auth login")
            return
        subprocess.run(["gh", "repo", "create", "serpOS", "--private",
                        "--source=.", "--remote=origin", "--push"], cwd=ROOT)
    else:
        print("==> Дальше: gh repo create serpOS --private --source=. --remote=origin --push")
        print("    (или перезапусти скрипт с флагом --github)")

if __name__ == "__main__":
    main()
