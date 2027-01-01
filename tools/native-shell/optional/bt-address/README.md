# A Bluetooth address for each phone

The chip has no address of its own. Until now the device tree gives every phone the same one. `oneli-bt-address` is a small service that makes a random address once, keeps it on the phone and sets it at every start, before the desktop uses Bluetooth.

On the phone, in this folder. Bluetooth has to run:

| Command | Does |
|---|---|
| `sudo ./oneli-bt-address install` | installs and starts it. **If something is paired, the address of now is kept,** so the keyboard stays paired. Otherwise a new one |
| `sudo oneli-bt-address status` | is it in use |
| `sudo oneli-bt-address back` | service away, from the next start the kernel's address counts again |

- The address is in `/var/lib/oneli-bt-address/address`, for root only. It is never printed or logged. **It must not be in an image for others:** without the file each phone makes its own at the first start.
- It is set for the chip in the phone only, not for a Bluetooth stick in the dock.

## Order for the next kernel

1. First this service on the phone.
2. Then a kernel with [`0001-oneli-no-fixed-bluetooth-address.patch`](0001-oneli-no-fixed-bluetooth-address.patch) inside. In the branch `oneli/margay6` it is [folded in](../clean-branch/README.md), so there is no patch to add.

**Only for a kernel from patch files:** the patch goes last, and `patches/0020` stays, because `0021`, the power key, needs its lines. The device tree of `margay5` differs by that one line only.

`bt-up` in the start program still has the old address. It is only for the RAM shell, and a recipe holds its hash.

## What the kernel does, from its source and tried

| Case | Result |
|---|---|
| `margay5`, address in the device tree | the service replaces it. If it is the same, nothing is done |
| kernel without it | the controller waits without an address, desktop and keyboard do not see it until the service sets one |
| Bluetooth off and on, or `bluetooth.service` restarted | the address stays, the kernel sets it again itself |
| driver loaded anew | the address is lost, the service starts again by itself (`udev` rule) |
| service fails | on `margay5` the old address is used. On a kernel without it there is **no Bluetooth** until `sudo systemctl restart oneli-bt-address` works |
| `back` on a kernel without the address | no Bluetooth |

One trap: in the two seconds after its start the controller runs without counting as powered. An address set then is lost and the controller disappears. So the service switches it on and off once before it replaces an address.

Looked at first: [`bootmac`](https://gitlab.postmarketos.org/postmarketOS/bootmac) of postmarketOS. It derives the address from the serial number and logs it, and cannot keep a given one. Nothing was copied.
