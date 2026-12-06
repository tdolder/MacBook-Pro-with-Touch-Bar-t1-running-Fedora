#!/bin/bash
# Touch Bar (T1 / iBridge) driver for MacBookPro14,2 on Fedora, via DKMS.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=/usr/src/appleibridge-0.1
WORK=$(mktemp -d)

sudo dnf install -y git dkms "kernel-devel-$(uname -r)" python3

if ! lsusb | grep -q "05ac:8600"; then
  echo "ERROR: iBridge (05ac:8600) not found."
  echo "If lsusb shows 05ac:1281 'Recovery Mode', the T1 firmware is gone:"
  echo "reinstall macOS via Internet Recovery and keep a macOS partition (see README)."
  exit 1
fi

git clone --depth 1 https://github.com/F13-Kr1pt0n/macbook-pro-touchbar-driver.git "$WORK/tb"
python3 "$HERE/patch-touchbar.py" "$WORK/tb"

sudo dkms remove -m appleibridge -v 0.1 --all 2>/dev/null || true
sudo rm -rf "$SRC"
sudo mkdir -p "$SRC"
sudo cp -r "$WORK/tb/." "$SRC"
sudo dkms add -m appleibridge -v 0.1
sudo dkms install -m appleibridge -v 0.1 -k "$(uname -r)"

# keyboard mode (Esc/F-keys/media keys); avoids switching USB configuration
echo "options apple_ibridge tb_mode_param=keyboard" | sudo tee /etc/modprobe.d/touchbar.conf
# hid-sensor-hub grabs the Touch Bar control interface; apple-ib-als triggers an IRQ warning on 7.x
echo "blacklist hid_sensor_hub" | sudo tee /etc/modprobe.d/no-sensor-hub.conf
echo "blacklist apple_ib_als"   | sudo tee /etc/modprobe.d/no-ib-als.conf
printf "apple-ibridge\napple-ib-tb\n" | sudo tee /etc/modules-load.d/touchbar.conf

sudo dracut --regenerate-all --force
rm -rf "$WORK"
echo "Done. Reboot to activate the Touch Bar."
