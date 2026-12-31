#!/usr/bin/env bash
# Build on a disposable Ubuntu runner with sudo and loop devices.
set -euo pipefail
trap 'echo "Pi image check failed at line $LINENO: $BASH_COMMAND" >&2' ERR
cd "$(git rev-parse --show-toplevel)"
mkdir -p dist
work=$(mktemp -d)
root=$work/root
loop=
cleanup() {
  if mountpoint -q "$root"; then sudo umount "$root" || return 1; fi
  if [[ -n $loop ]]; then sudo losetup -d "$loop"; fi
  rm -rf "$work"
}
trap cleanup EXIT
mkdir "$root"
url=https://downloads.raspberrypi.com/raspios_oldstable_lite_arm64/images/raspios_oldstable_lite_arm64-2026-12-31/2026-12-31-raspios-bookworm-arm64-lite.img.xz
digest=daacfbcea176bd218e0d7434916a54169e80fc5141df3058da3853ce46e09acb
curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 "$url" -o "$work/pi.img.xz"
echo "$digest  $work/pi.img.xz" | sha256sum -c -
xz -d "$work/pi.img.xz"
loop=$(sudo losetup --find --show --partscan "$work/pi.img")
sudo udevadm settle
sudo mount -o nodev,nosuid,noexec "${loop}p2" "$root"
grep -q '^VERSION_CODENAME=bookworm
sudo test -d "$root/usr/lib/aarch64-linux-gnu"
payload=$root/opt/pyraclaw-source
sudo mkdir -p "$payload"
git archive HEAD hub/src hub/pyproject.toml hub/install.sh hub/systemd hub/avahi hub/config.example.toml tools/provision.py docs/PROVISIONING.md images/README.md |
  sudo tar --no-same-owner -x -C "$payload"
sudo install -m755 images/setup.sh "$root/usr/local/sbin/pyraclaw-setup"
git rev-parse HEAD | sudo tee "$payload/REVISION" >/dev/null
echo 'Pyra Claw by Victorious. Run sudo pyraclaw-setup YOUR_TRUSTED_LAN_CIDR to install the hub.' |
  sudo tee -a "$root/etc/motd" >/dev/null
sudo umount "$root"
sudo mount -o ro,nodev,nosuid,noexec "${loop}p2" "$root"
sudo cmp images/setup.sh "$root/usr/local/sbin/pyraclaw-setup"
# Inspect stored bits without allowing execution from the mounted image.
[[ $(sudo stat -c %a "$root/usr/local/sbin/pyraclaw-setup") == 755 ]]
sudo cmp hub/install.sh "$payload/hub/install.sh"
sudo test -s "$payload/hub/src/pyra_hub/main.py"
sudo test ! -e "$root/etc/pyra-claw/node-credentials"
sudo umount "$root"
sudo losetup -d "$loop"
loop=
xz -T2 -3 -c "$work/pi.img" > dist/pyraclaw-pi5.img.xz
xz -t dist/pyraclaw-pi5.img.xz
 "$root/usr/lib/os-release"
sudo test -d "$root/usr/lib/aarch64-linux-gnu"
payload=$root/opt/pyraclaw-source
sudo mkdir -p "$payload"
git archive HEAD hub/src hub/pyproject.toml hub/install.sh hub/systemd hub/avahi hub/config.example.toml tools/provision.py docs/PROVISIONING.md images/README.md |
  sudo tar --no-same-owner -x -C "$payload"
sudo install -m755 images/setup.sh "$root/usr/local/sbin/pyraclaw-setup"
git rev-parse HEAD | sudo tee "$payload/REVISION" >/dev/null
echo 'Pyra Claw by Victorious. Run sudo pyraclaw-setup YOUR_TRUSTED_LAN_CIDR to install the hub.' |
  sudo tee -a "$root/etc/motd" >/dev/null
sudo umount "$root"
sudo mount -o ro,nodev,nosuid,noexec "${loop}p2" "$root"
sudo cmp images/setup.sh "$root/usr/local/sbin/pyraclaw-setup"
# Inspect stored bits without allowing execution from the mounted image.
[[ $(sudo stat -c %a "$root/usr/local/sbin/pyraclaw-setup") == 755 ]]
sudo cmp hub/install.sh "$payload/hub/install.sh"
sudo test -s "$payload/hub/src/pyra_hub/main.py"
sudo test ! -e "$root/etc/pyra-claw/node-credentials"
sudo umount "$root"
sudo losetup -d "$loop"
loop=
xz -T2 -3 -c "$work/pi.img" > dist/pyraclaw-pi5.img.xz
xz -t dist/pyraclaw-pi5.img.xz
