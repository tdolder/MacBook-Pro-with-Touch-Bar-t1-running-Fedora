#!/bin/bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
sudo install -m 644 "$HERE/90-apple-nvme-d3cold.rules" /etc/udev/rules.d/
sudo install -m 755 "$HERE/mbp-sleep-fix" /usr/lib/systemd/system-sleep/
sudo grubby --update-kernel=ALL --args="mem_sleep_default=s2idle"
echo "Done. Reboot, then test with: systemctl suspend"
