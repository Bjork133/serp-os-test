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
