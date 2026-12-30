# Two battery gauges · issue 58

Offline source comparison with installed margay4-paired. No build or start released.
The two patches follow the 119 paired patches. No changes to the installed recipe.

* 0013 selects charge units for Qualcomm property replies. The existing getter returns full and design charge in µAh. No scaling, no new firmware requests. The main charge counter stays a counter. There is no main charge_now.
* 0014 reads BQ27426 remaining and full charge at 0x0c and 0x0e once per poll. It converts mAh to µAh. Design is the board's 712000 µAh. An error, zero full value, full above twice design or remaining above full invalidates both readings. They expire with the sample. The static design value stays available.
* The two reads share the existing sample deadline. Slow I/O can still stop the outputs. No transfers in sysfs getters. Neither value enters control decisions. Scope remains Device until the readings and the system's low battery behaviour have been reviewed.

## Offline check

Run `./check /path/to/linux /path/to/prepared-arm64-output` with the cross compiler environment set, or omit the second path for host tests alone. The first directory must contain the unmodified 6ae444199945 Qualcomm source. The check verifies both sides of both patches, runs the paired model and gauge cases, and prints the source recipe number.

## Before any start

This is input for a later reviewed kernel. The installed reader and control service select the exact paired release. A new name must be staged with matching reader and service conditions and a tested way back. Never start this source alone or let the old direct reader compete with the driver. Retain installed paired as fallback. Dropping this optional recipe leaves paired unchanged.

After a separate release, compare both full and design values, flip remaining charge and both percentages with UPower. Check that main covers one pack only. Stock Android recorded 2660000 µAh main and 3372000 µAh together. The model name alone cannot establish design charge. Check actual UPower energy values and Plasma before claiming a combined reading. Do not substitute the main charge counter for remaining charge.
