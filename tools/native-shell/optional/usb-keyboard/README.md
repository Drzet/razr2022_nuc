# The phone as a keyboard for cat5

For a cat5 without keyboard and screen that hangs on the phone by USB, but whose firewall (ufw) drops SSH on the cable. The phone becomes a USB keyboard, logs in on cat5's text console with the name and password typed on the phone, and lets SSH in.

Run on the phone itself, not over the USB cable, and leave the window open until it ends (about a minute):

    sudo python3 cat5-keys

**What it changes on cat5:** one firewall rule, SSH on `usb0` only. The way back, on cat5:

    sudo ufw delete allow in on usb0 to any port 22 proto tcp

**What it changes on the phone:** the keyboard is gone again at the end, also after an error or Ctrl+C. The address service for cat5 on `usb0` and IP forwarding stay on until the next restart.

If the password has one of `@ # " \ | ~ £`, it asks for the keyboard language set on cat5.

**Tested in an emulator** (x86, Linux 7.4, virtual USB, real login, stand-ins for sudo, ufw and SSH):
- right password: the rule arrives once, with and without a sudo password
- wrong password, no PC, Ctrl+C, USB that refuses to come back at first: stops with one sentence, the phone's USB is as before
- the password was in no file, history, program argument or screen

**Not tested:** the real phone, the real cat5, a cable pulled while it types (then press Ctrl+C), the `gb` keyboard.
