.PHONY: pkgs iso test clean
pkgs:  ; ./scripts/build-pkgs.sh
iso:   ; ./scripts/build-iso.sh
test:  ; ./scripts/test-qemu.sh
clean: ; rm -rf work out
