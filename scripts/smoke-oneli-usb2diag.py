#!/usr/bin/env python3
"""Diskless QEMU virt; explicitly not Oneli/UDC emulation."""
import argparse
import json
from pathlib import Path
import subprocess
import time

RELEASE = "7.3.0-rc6-oneli-usb2diag1-g8358090d0078"


def run(mode, image, ramdisk, logs):
    extra = {"shutdown": "razr.radio_qemu_shutdown=1", "hold": "",
             # Synthetic, non-allocated fixture values, never bound to USB:
             "no-controller": "razr.usb_diag=1 razr.usb_vid=0x1111 razr.usb_pid=0x2222"}[mode]
    cmd = ["qemu-system-aarch64", "-machine", "virt", "-cpu", "cortex-a57",
           "-smp", "2", "-m", "1024", "-accel", "tcg", "-nodefaults",
           "-nographic", "-serial", "stdio", "-monitor", "none",
           "-no-reboot", "-kernel", str(image), "-initrd", str(ramdisk),
           "-append", "console=ttyAMA0,115200 rdinit=/init " + extra]
    (logs / (mode + ".command.json")).write_text(json.dumps(cmd) + "\n")
    log = logs / (mode + ".log")
    with log.open("wb") as stream:
        proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT)
        try:
            if mode == "shutdown":
                if proc.wait(timeout=120) != 0:
                    raise RuntimeError("QEMU shutdown nonzero")
            else:
                marker = "RAZR_USB_ACM_RESIDENT_HOLD_FALLBACK" if mode == "no-controller" else "RADIO_EARLY_HOLD"
                deadline = time.monotonic() + 120
                while marker not in log.read_text(errors="replace"):
                    if proc.poll() is not None or time.monotonic() >= deadline:
                        raise RuntimeError("missing hold marker: " + mode)
                    time.sleep(0.5)
                time.sleep(3)
                if proc.poll() is not None:
                    raise RuntimeError("guest did not stay alive: " + mode)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            (logs / (mode + ".exit")).write_text(str(proc.returncode) + "\n")
    text = log.read_text(errors="replace")
    required = ["RADIO_EARLY_PID1=1", "RADIO_EARLY_RELEASE=" + RELEASE,
                "RADIO_EARLY_INSMOD_OK=kernel/drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko",
                "RADIO_EARLY_READY_V1"]
    if mode == "shutdown":
        required += ["RADIO_EARLY_QEMU_SHUTDOWN", "reboot: Power down"]
    else:
        required += ["RADIO_EARLY_HOLD"]
    if mode == "no-controller":
        required += ["RAZR_USB_ACM_KMSG_DEVICE_PRESENT", "RAZR_USB_ACM_UDC_ABSENT",
                     "RAZR_USB_ACM_RESIDENT_HOLD_FALLBACK"]
    forbidden = ["Kernel panic", "RADIO_EARLY_MOUNT_FAILED", "RADIO_EARLY_INSMOD_FAILED",
                 "RAZR_USB_ACM_BOUND=", "RAZR_USB_ACM_READY_V1", "RAZR_USB_ACM_MODULES_FAILED"]
    if mode != "shutdown":
        forbidden += ["RADIO_EARLY_QEMU_SHUTDOWN", "reboot: Power down"]
    if mode != "no-controller":
        forbidden += ["RAZR_USB_ACM_"]
    for marker in required:
        if marker not in text:
            raise RuntimeError(f"{mode}: missing {marker}")
    for marker in forbidden:
        if marker in text:
            raise RuntimeError(f"{mode}: unexpected {marker}")
    print("QEMU_" + mode.upper().replace("-", "_") + "_PASS")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("image", "ramdisk", "logs"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    a.logs.mkdir(parents=True, exist_ok=True)
    for mode in ("shutdown", "hold", "no-controller"):
        run(mode, a.image, a.ramdisk, a.logs)
