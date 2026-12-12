# Round 28 · Acer offline Test 7 packaging

Owner-local only. Agents paused. Preserve Test 6 and the original three matched inputs. Use oneli-test7.pyz (SHA-256 50701ea619b2b86be5f3f518fec9d818aa067e80f7cbe89d55c8300b511ea34a) with the original oneli directory. Reuse Boot 5577916b and pinned AOSP unpacker with Test 5 template and Round 27 init. Output to fresh test7 directory. Return manifest and summary or first error. Keep images private.

Coordinator to compare manifest with accepted pins and Test 6, including kernel, init, non-init records, layout, candidate hash and independent unpack. Stop before any hardware trial. No device commands or new builds.
