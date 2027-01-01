# #142 — diagnostic selection, not a release

## Data-port regression assessment

Source: the exact UCSI blob 96bebc35a065c36dd26332cb7ec1def5bb5b3e79
(Drzet/linux 252b9e4b512f0001fa868350b90e5f95ec2a7876). The existing
0010 unknown-partner exception is unchanged. The initial registration
already applies the USB data flag guard.

- [18 Dec note (i)](https://github.com/Drzet/razr2022_nuc/commit/fa4a976d9871a4fe17836934f4564b8021959fd3):
  initial working dock host/sink, USB2 + RTL8153; DP-watch 2306.15
  host/disconnected/2 devices → 2307.16 host/connected/6 devices.
- [Note (i) addendum](https://github.com/Drzet/razr2022_nuc/commit/cc84479b79669e6bbf5a1cbb93ef3e8f3f1a76ee):
  after UCSI reload, 3690.45 host/2 → 3691.46 host/6,
  RTL8153 up 3691.57; actual Ethernet traffic. This supports the
  dock's initial-registration path, where a known host partner needs the
  USB flag. [INFERRED] The dock advertises that bit in working sessions;
  the raw flag itself was not retained. It is not proof of hotplug safety.
- [Note (j)](https://github.com/Drzet/razr2022_nuc/commit/718488c762a7f148cc8f493d10e97a07880fd595):
  PC cable initially connected with type=0, then retained gadget;
  after dock/PC/dock, connected change=0004 lacked CONNECT_CHANGE,
  then change=0a04/0800 partner types 1 then 2; 0010 restored dock host
  at 94.1 s, USB hub, Ethernet and 1440p DP. No raw partner_flags
  in the saved text. Type=2 identifies UFP, not the data capability bit.
- [0026](https://github.com/Drzet/razr2022_nuc/commit/3405c117dad2096f27665ded3709abc0a27bf049)
  documents hub restart ~0.1–1.1 s after dock connection, separate from
  the data flag. Existing Oneli host deferral waits for ALT_MODE or 2 s.
- cat5 works with the cable present at initial registration [INFERRED
  data flag]; the unknown-type retention exception means the observation
  alone cannot prove the bit. The #101 device-return distinction remains.

With #164, a known DFP or UFP without USB data reports NONE; an event
with the flag set later and CONNECT_CHANGE or PARTNER_CHANGE applies
DEVICE/HOST normally. For HOST, 0026 still defers if required.
NONE cancels a pending host start. If the flag arrives without either
event, the one-shot connection check updates status but returns early for
an already connected partner; it does not reapply the role. A flag-only
late or lost event can therefore strand USB. #101 tracks late partner
*type*, not same-type flag changes, so it is not a remedy for that case.
No regression-free claim; select log-only first, or retain a separately
bootable unmodified kernel and do ordinary cat5/dock cold/reattach checks
before selecting the guard. A failed or missing bit is a stop, not a
reason to reset the connector or force a role.

## Optional instrumentation (new independent selection)

- 0002 promotes the existing successful GET_CONNECTOR_STATUS log to info,
  including initial registration, acknowledged events and existing
  connection checks. No new UCSI requests. Record connected, change,
  partner_type, partner_flags (hex), sourcing and length. The exact ucsi.h
  defines raw partner_flags bit 0 (0x1) as USB, bit 1 (0x2) as ALT_MODE,
  bits 2/3 (0x4/0x8) as USB4 GEN3/GEN4; do not infer from role.
- 0003, Oneli SM8350 backend only, marks pending on USB property notifications.
  The normal power_supply_changed uevent reads USB_TYPE (property 6);
  following its successful GET, one additional property 7 GET is issued
  per pending notification batch, under the existing request mutex.
  Property 7 has an independent completion and result; late responses
  cannot satisfy normal requests. Timeout/transport error disables new
  diagnostic GETs for the boot, without changing the original result.
  Notification registration is also serialized on Oneli so it cannot
  overlap the added GET. No SET, votes, limits, USB_TYPE output change,
  new polling or writes. The extra GET can delay a property read by up
  to the GLINK send timeout plus one second; omit this optional patch
  for rollback. If uevent generation fails before USB_TYPE, a normal
  USB_TYPE sysfs read consumes the pending notification. A timeout or absent
  notification is inconclusive, not a classification.
- Both patches independent of #164. Do not change the existing recipe.
  No live phone run, full compilation or CI performed. Source baselines
  verified by Git blob hashes. 0002 checked alone and after #164, including
  independent reversal. 0003 checked against 6ae444199945 and after
  margay4-gauges/0013-main.patch (result 993db84d3328de8e4d734639bda2df46df375805).
  Both applied/reversed in scratch.

Once coordinator selects and releases diagnostics, normal charger attach
once, then retain timestamped kernel log lines matching oneli-ucsi status
and oneli-adapter, plus existing qcom-battmgr-usb online, usb_type,
input_current_limit, current_max and current_now. An optional manual
read of usb_type is read-only if no adapter line appears. No force-role,
no current override. Compare flags and property 7 with stock definitions:
6/7 differing is a reporting/classification distinction, not proof of
physical charging capability; 7 indicating SDP and no data flag points
to classification mismatch; 7 indicating dedicated/charging port but
limit 100 mA points toward limit policy/request or firmware enforcement.
Correct classification plus low limit is not itself proof of a missed
request. If the charger yields normal values, retain as non-reproduction.
USB-C to C remains the existing fallback.

## Upstream draft

upstream-draft.patch is a separate mail-ready *diff and message draft*,
checked on torvalds/linux master 4282ca8931bb8199f569bb2bb46752b22b6b31f4
(blob ef9b1c9ce73f1d9d7fd937863487c5a06466d76b). No Oneli diagnostic
is part of it. No author sign-off added: owner must approve, review
author identity and check MAINTAINERS/get_maintainer.pl on submission
base, then sign off if appropriate. Nothing sent or published upstream.
