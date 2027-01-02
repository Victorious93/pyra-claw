VictorHub replaces the Pyra Claw display name. Existing devices may still advertise Pyra Claw. Open **VictorServer · View fleet** from setup or the dashboard for the read-only SSH tunnel instructions. See [VictorHub setup](VICTORHUB.md).

VictorHub hardware preview by Victorious. See [hardware setup](../images/README.md). Pi 5 needs online initial setup. Classic ESP32 needs local USB provisioning. Both require hardware testing. VictorBridge catalog IDs are pyra-claw-pi5-hub and pyra-claw-esp32-wake.

VictorServer preview by Victorious. Run `python3 tools/victorserver.py` from source for local Linux resource and service status. Optional `--json` output. No hub required. Pi validation pending. The optional `python3 tools/victorserver_web.py` viewer works over an SSH tunnel. See the README for phone setup. On the existing VictorLinux coordinator host, --fleet-dir enables a read-only paired device summary. See the README for setup. Live verification pending.
