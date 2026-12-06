#!/bin/bash
# Cirrus CS8409 audio for MacBookPro14,2 (davidjo/snd_hda_macbookpro) via DKMS.
# The repo stays in ~/snd_hda_macbookpro because DKMS rebuilds from it on kernel updates.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
DIR="$HOME/snd_hda_macbookpro"

sudo dnf install -y gcc make patch wget git dkms python3 "kernel-devel-$(uname -r)"

[ -d "$DIR" ] || git clone https://github.com/davidjo/snd_hda_macbookpro.git "$DIR"

# Linux 7.3+ turned codec->jacktbl into a linked list
if grep -q "jacktbl_last" "/usr/src/kernels/$(uname -r)/include/sound/hda_codec.h" 2>/dev/null; then
  python3 "$HERE/patch-audio.py" "$DIR"
  git -C "$DIR" -c user.name=local -c user.email=local@local commit -qam "kernel 7.3 jacktbl linked list" || true
fi

cd "$DIR"
sudo ./install.cirrus.driver.sh -i
echo "Done. Check 'dkms status' (should say installed), then reboot."
