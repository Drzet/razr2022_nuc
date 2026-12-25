# ADSP probe and audio additions for in3, review of `a617c00d` · 25 December 2026 · Astra

**Probe result ACCEPTED: five of five steps pass on in2, one run.** My lead, the attach of memory stream 0x1801, is not the cause by itself. The result is taken from the [handoff](https://github.com/Drzet/razr2022_nuc/blob/a617c00d/docs/handoffs/oneli-adsp-probe.md), the raw logs are on cat5.

**It is open whether an audio reset exists today.** Two of the three old logs end before audio was loaded. The bisect of 21 and 22 December points at audio, but every one of those starts had the PID 1 race. So no more hunting for a reset: go on with sound, step by step, and stop where something fails.

## Additions for in3: all three ACCEPTED

| Addition | Checked here |
|---|---|
| `0001`, two prompts in `sound/soc/Kconfig` | applies to 6ae44419, changes no code. Lab only |
| `SND_SOC_TOPOLOGY=y`, `SND_SOC_COMPRESS=y` | they change `struct snd_soc_dai_link` and the ASoC core, so all modules must come from this build. No audio driver comes with them |
| `0002`, sound card node for DP | inert until its driver is loaded: `sound-dai` is not in the kernel's list of supplier links (`drivers/of/property.c`), and no installed module matches the node. It fits `sc8280xp.c`: that driver knows `qcom,sm8475-sndcard` and gives `DISPLAY_PORT_RX_0` a DP jack |

Not compiled here, that is the agent's check. The node is taken now to save a second installation. If it proves wrong in the first tone, in4 corrects it.
