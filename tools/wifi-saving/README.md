# Wi-Fi saving

`wifi-lock-powersave` switches Wi-Fi power saving on while the screen is locked and off when it is unlocked. With the screen off it took the draw from about 320 to 196 mA on `margay3` ([#76](https://github.com/Drzet/razr2022_nuc/issues/76)).

- **It follows the screen lock of the desktop,** not the screens: a monitor on the dock does not matter. Every 30 s it looks again, so a reconnect does not undo it.
- It never disconnects Wi-Fi. NetworkManager keeps `wifi.powersave = 2`, so without the service saving is off.
- It runs as a user service. Only the switch itself needs root, for that a `sudo` rule allows `set on` and `set off`, nothing else.

On the phone, in this folder, as the desktop's user, not as root:

| Command | Does |
|---|---|
| `bash wifi-lock-powersave install` | installs script, `sudo` rule and service, and starts it. Asks for the password |
| `wifi-lock-powersave status` | saving, screen lock, service |
| `systemctl --user stop wifi-lock-powersave` | off until the next login |
| `wifi-lock-powersave uninstall` | all of it away, saving off |

The script writes the service file itself. It is the copy installed on the phone, byte for byte as posted in [#138](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8252940563).
