#!/usr/bin/env bash
# Clean checkout only. Build the classic ESP32 Dev Module, 4 MB flash.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
mkdir -p dist
out=$PWD/dist/pyraclaw-esp32dev.bin
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive HEAD firmware/esp32-wake | tar -x -C "$work"
cd "$work/firmware/esp32-wake"
test ! -e include/config.h
sed -E 's/^(#define (WIFI_SSID|WIFI_PASS|MQTT_HOST) +).*/\1""/' include/config.example.h > include/config.h
grep -Eq '^#define WIFI_SSID +""$' include/config.h
pio run -e esp32dev
build=.pio/build/esp32dev
boot=$(find "${PLATFORMIO_CORE_DIR:-$HOME/.platformio}/packages/framework-arduinoespressif32" -name boot_app0.bin -print -quit)
test -s "$boot"
python -m esptool --chip esp32 image_info "$build/firmware.bin"
python -m esptool --chip esp32 merge_bin -o "$out" \
  0x1000 "$build/bootloader.bin" 0x8000 "$build/partitions.bin" \
  0xe000 "$boot" 0x10000 "$build/firmware.bin"
python - "$out" "$boot" <<'PY'
from pathlib import Path
import sys
data = Path(sys.argv[1]).read_bytes()
if len(data) > 4194304:
    sys.exit("Flash overflow")
for offset, path in [(4096, "bootloader.bin"), (32768, "partitions.bin"),
                     (57344, sys.argv[2]), (65536, "firmware.bin")]:
    part = (Path(".pio/build/esp32dev") / path).read_bytes()
    if not part or data[offset:offset+len(part)] != part:
        sys.exit(f"Bad segment at {offset:#x}")
PY
