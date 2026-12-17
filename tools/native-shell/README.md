# USB-only RAM shell reference

Imported from [Claude's first handset shell](https://github.com/Drzet/razr2022_nuc/tree/8370ef414e615023805eb10610b3da2e907855d7/tools/native-shell). See [integration status](../../docs/NATIVE_SHELL.md) for the reported image, differences from the qualified profile and later hardware patches.

This is a development reference. The scripts use a fixed workspace, replace prior outputs and install build dependencies. Preserve existing inputs and results. Use the project's reviewed packaging and recovery process for any future trial.

- The build uses the producer Image and extracts libcomposite, u_serial and usb_f_acm from modules.tar.zst. It compares module release strings and builds a static BusyBox 1.36.1.
- PID 1 exposes a root ACM terminal without network services or automatic storage mounts. The shell can change system state. Use only on an owner-controlled USB link.
- The original PID 1 requests reboot on shell exit and has a 30-minute recovery timer. Later branch versions behave differently.
- The source here carries no later display, networking, storage or WLAN changes.
