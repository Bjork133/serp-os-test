if [ "$(tty)" = "/dev/tty1" ] && [ -z "$WAYLAND_DISPLAY" ]; then
    exec cage -- env QT_QPA_PLATFORM=wayland WLR_RENDERER_ALLOW_SOFTWARE=1 calamares -d
fi
