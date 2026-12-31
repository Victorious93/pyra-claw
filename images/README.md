# Pyra Claw hardware preview

Get both files and SHA256SUMS from the same [hardware prerelease](https://github.com/Victorious93/pyra-claw/releases). Check the source commit and run `sha256sum -c SHA256SUMS` before writing. The two devices need separate files. Flashing overwrites data. Back up first and confirm the destination.

## Pi 5

Write pyraclaw-pi5.img.xz as a custom image in Raspberry Pi Imager to a spare microSD. Boot with Ethernet on a trusted LAN, a monitor and keyboard. Complete the normal Raspberry Pi OS local account setup. Run the following with your own trusted subnet.

```bash
sudo pyraclaw-setup 192.168.1.0/24
sudo systemctl status pyra-hub mosquitto
```

This is a Bookworm Lite ARM64 setup image. The hub source is included under /opt/pyraclaw-source. First setup requires internet for apt and pip. It configures UFW, chrony and MQTT, and generates credentials locally. Keep the printed token private. The node values are in /etc/pyra-claw/node-credentials, accessible to root. Do not redistribute a configured card.

## Classic ESP32 Dev Module, 4 MB only

Disconnect actuators and PC wiring. Use an unprovisioned board. The merged file includes bootloader, partitions, OTA initializer and app and overwrites the NVS region. Do not use it as an OTA update or for S3/C3 boards. Replace the serial port below.

```bash
python3 -m venv .flash
.flash/bin/pip install esptool==4.8.1
.flash/bin/python -m esptool --chip esp32 --port /dev/ttyUSB0 write_flash 0x0 pyraclaw-esp32dev.bin
```

Follow [USB provisioning](../docs/PROVISIONING.md) for your own Wi-Fi, broker, node credentials and PC MAC. Check hello and heartbeat with outputs disconnected. No physical power test has been performed.

## Build from a clean commit

Run `bash images/esp32.sh` with PlatformIO and esptool 4.8.1, or `bash images/pi5.sh` on a disposable Ubuntu 24.04 runner with sudo, loop devices and xz. Both package committed sources from HEAD. The Pi build verifies the [official base image](https://www.raspberrypi.com/software/operating-systems/) before mounting. PR builds upload separate Actions artifacts. Successful hardware builds on main create a prerelease tied to the source SHA.
