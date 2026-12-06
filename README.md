# Linux on the MacBook Pro 13" 2017 (4 Thunderbolt ports, Touch Bar) – MacBookPro14,2

Scripts and patches that get **Touch Bar, audio, webcam, Wi‑Fi and suspend** working on a
MacBookPro14,2 (T1 chip) with **Fedora 45 KDE** and **Linux 7.2 / 7.3**.

The upstream drivers ([F13-Kr1pt0n/macbook-pro-touchbar-driver](https://github.com/F13-Kr1pt0n/macbook-pro-touchbar-driver)
and [davidjo/snd_hda_macbookpro](https://github.com/davidjo/snd_hda_macbookpro)) no longer build on
Linux 7.x. This repo applies small patches on top of them; all credit for the drivers goes to their authors.

| Component | Status |
|---|---|
| Keyboard / trackpad | works out of the box (`applespi`) |
| Wi‑Fi (BCM43602) | works after installation (see note) |
| Webcam | works once the T1 is healthy (`uvcvideo`) |
| Touch Bar (Esc, F‑keys, media keys) | works with `touchbar/` |
| Audio (Cirrus CS8409) | works with `audio/` |
| Suspend (s2idle) | works with `sleep/` |
| Ambient light sensor | disabled (driver warns on 7.x) |
| Touch ID | not supported |

## ⚠️ Keep macOS: do not wipe the whole disk

On T1 Macs the T1's own firmware does not survive a full disk wipe. Afterwards `lsusb` shows
`05ac:1281 Apple Mobile Device [Recovery Mode]` instead of `05ac:8600 iBridge`, and Touch Bar
and webcam stop working.

Fix: reinstall macOS through Internet Recovery (**⌘ + ⌥ + R**), shrink it in Disk Utility
(add a FAT partition, e.g. 125 GB) and in the Fedora installer delete **only that FAT partition**
("Share disk with other operating systems"). Leave the EFI and APFS partitions alone.
The warning about a /boot/efi smaller than 500 MiB can be ignored.

Don't enable disk encryption: the keyboard isn't available at the LUKS prompt.

## Wi‑Fi in the live session

In the live ISO the Wi‑Fi may reject a correct password. After installing to disk it worked fine.

## Installation

```bash
sudo dnf upgrade --refresh && sudo reboot
git clone https://github.com/tdolder/MacBook-Pro-with-Touch-Bar-t1-running-Fedora.git
cd MacBook-Pro-with-Touch-Bar-t1-running-Fedora
./touchbar/install-touchbar.sh
./audio/install-audio.sh
./sleep/install-sleep.sh
sudo reboot
```

Fn toggles between F‑keys and media keys.

## What the patches do

**Touch Bar** (`touchbar/patch-touchbar.py`)
1. `apple-ib-tb.c`: moves `struct tb_touch` above its first use (*field has incomplete type*).
2. `apple-ibridge.c`: Linux 7.3 removed `struct acpi_driver`; the iBridge coordinator is now a
   `platform_driver` bound through `acpi_match_table`.
3. `apple-ibridge.c`: `usb_set_configuration()` was called from within the HID probe of the same
   USB device, which deadlocks (`modprobe` stuck in state D). Replaced with
   `usb_driver_set_configuration()`; the driver is also set to keyboard mode.

Also needed: `hid_sensor_hub` is blacklisted, otherwise it claims the Touch Bar control
interface and the bar stays dark.

**Audio** (`audio/patch-audio.py`)
Linux 7.3 turned `codec->jacktbl` from a `snd_array` into a linked list
(`jacktbl`, `jacktbl_last`, `jacktbl_used`, `->next`). The patch rewrites the four places in
`cirrus_apple.h` the same way the kernel's own `jack.c` does it. Note: the old
`install.cs8409.manual.sh` no longer exists; use `install.cirrus.driver.sh -i`.

**Suspend** (`sleep/`)
- `s2idle` instead of `deep`
- `d3cold_allowed=0` for the Apple NVMe SSD (udev rule)
- a systemd sleep hook that unloads `brcmfmac`, `thunderbolt` and the Touch Bar driver before
  suspend and reloads (and rebinds) them on resume. Without this the Mac hangs or reboots on wake.

## After kernel updates

DKMS rebuilds both drivers automatically. If the Touch Bar or audio disappears, run
`dkms status`: `added` instead of `installed` means the build failed. Check
`/var/lib/dkms/<module>/0.1/build/make.log`.

## Tested on

- MacBookPro14,2, firmware 529.140.2.0.0
- Fedora 45 KDE Plasma, kernel 7.2.11 and 7.3.7
- macOS kept on a separate APFS partition

## License

Patches and scripts: GPL-2.0, same as the drivers they modify.
