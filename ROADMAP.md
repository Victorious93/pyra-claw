# VictorHub hardware and phone roadmap

The [hardware preview](images/README.md) contains a Pi 5 setup image and classic ESP32 firmware. [VictorBridge](https://github.com/Victorious93/VictorBridge/blob/main/catalog/README.md#pyra-claw-hardware-downloads) pins the downloads. The following work requires implementation or physical evidence.

## Computers

- [x] Add [VictorHub](docs/VICTORHUB.md) with a read-only loopback dashboard on 8788 and separate local, confirmed PC wake. No automatic dispatch or PC readiness claim.

- [x] Add optional local VictorLinux device summaries to VictorServer CLI, JSON and web views.
- [ ] Check the summary against a live coordinator as a worker disconnects, pauses and reconnects. Verify revocation removes the row after refresh.

- [ ] Pair the Pi 5 with the optional [VictorLinux coordinator](https://github.com/Victorious93/VictorLinux/blob/main/docs/raspberry-pi.md). Accept a bounded wake request with an expiry and unique ID. Return actual readiness separately from command delivery. Never replay a pulse on timeout.
- [ ] Prefer Wake-on-LAN. Require separate approval for the isolated power switch. Link to the paired [VictorKVM console](https://github.com/Victorious93/VictorKVM/blob/main/ROADMAP.md) or RustDeskV desktop with distinct permissions. Leave AI scheduling to VictorLinux.

## Phones

- [x] Show temporary phone and Linux rows, reported battery, charging and thermal stress, connection and active job counts in VictorServer. Stable identity, last-seen time, numeric temperature and physical bay mapping remain open.

- [ ] Add a Phone Rack view in the existing companion and VictorLinux for three to four enrolled Android phones on a powered USB hub or private Wi-Fi. Start with read-only identity, last seen, battery, temperature, workload, connection and available permissions. Show stale or unavailable readings explicitly.
- [ ] Add opt-in live thumbnails, full screen and up to three concurrent views. Test USB-authorized scrcpy locally, RustDeskV for remote sessions and Droidcommand-AI for supervised actions. Respect Android capture prompts and secure screens. Test stock Android first and expose Shizuku or root features only with separate grants.
- [ ] Allow selected file transfers, terminal launch, approved workload assignment, disconnect and revoke per phone. Test two similar phones swapping ports. A software session must follow the paired identity. Never transfer a charging rule to an unknown phone.

## Hardware and power

- [ ] Map each ESP32 channel to a confirmed physical port. Verify data continuity, independent switching, isolation, thermal readings, hub current limits and restart behavior before enabling automation. A USB power cut cannot guarantee a phone reboot.
- [ ] Add opt-in charge windows with hysteresis (example 30–80%), manual override, cooldown, stale-sensor suspension and overheating or offline alerts. Evaluate fan control and physical button actuators separately with explicit confirmation and safe timeouts.
- [ ] Bench sequence: boot a spare Pi card, verify local credentials and provisioning with loads disconnected, confirm heartbeat and denied commands, then test one isolated channel before multiple loads. Record board, image digest, firmware, observed state and failures. No physical pass is recorded yet.
