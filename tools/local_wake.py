"""Manual wake only. No hub credentials, MQTT, physical power or job dispatch."""

import fcntl
import os
import re
import stat
import time
import uuid

from pyra_hub.wol import send_wol


def _private(fd, kind):
    info = os.fstat(fd)
    if not kind(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("use an owner-only directory (0700) and files (0600)")
    if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
        raise ValueError("linked files are not supported")
    return info


def _target(directory):
    fd = os.open("wake.mac", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        _private(fd, stat.S_ISREG)
        raw = os.read(fd, 32)
    finally:
        os.close(fd)
    if not re.fullmatch(rb"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\n?", raw):
        raise ValueError("expected one colon-separated MAC in wake.mac")
    mac = raw.decode("ascii").strip()
    if int(mac[:2], 16) & 1 or mac == "00:00:00:00:00:00":
        raise ValueError("expected a unicast PC MAC in wake.mac")
    return mac


def request_wake(folder):
    """Use a per-owner lock and reserve the cooldown before sending, even on error."""
    if os.geteuid() == 0:
        raise ValueError("run wake as the local owner without sudo")
    directory = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        _private(directory, stat.S_ISDIR)
        mac = _target(directory)
        flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open("wake.lock", flags, 0o600, dir_fd=directory)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = _private(fd, stat.S_ISREG)
            if info.st_size and time.time() - info.st_mtime < 30:
                raise ValueError("wake already attempted, wait 30 seconds")
            request_id = str(uuid.uuid4())
            if os.write(fd, request_id.encode("ascii")) != len(request_id):
                raise OSError("cannot reserve wake request")
            os.fsync(fd)
            if send_wol(mac) != 102:
                raise OSError("incomplete Wake-on-LAN send")
            return {"request_id": request_id, "packet": "sent", "worker_readiness": "unknown"}
        finally:
            os.close(fd)
    finally:
        os.close(directory)
