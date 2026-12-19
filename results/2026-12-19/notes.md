# 2026-12-19 reproduction (Raspberry Pi 5, kernel 6.18.65+rpt-rpi-2712)

Mode: 2304x1296 (line time about 13.4 us, 0xFFFF lines about 0.88 s).
Fixed controls: AeEnable=False, AwbEnable=False, ExposureTime=10000 us,
AnalogueGain=1.0, ColourGains=(1.5, 1.5). 10 ms is 748 lines in this mode.

Runs 1 and 2 use `driver/imx708.c` at a6ab2bd (upstream source plus two `[5489]`
debug logs only), srcversion 5E2CADE6C0B08479001BD4D.
Runs 3 and 4 use 9988987 (a6ab2bd plus the fix), srcversion 8C92FAE2D68F4756ECC54EB.
Both modules were loaded from `updates/`.

## Run 1: scripts/5489_repro.py (0.1 s -> 1.5 s while streaming)

```
[258.470750] imx708 11-001a: [5489] frame length in=7484 shift 0->0 write=7484 ret=0
[258.470910] imx708 11-001a: [5489] exposure lines=748 shift=0 write=748 ret=0
[261.289445] imx708 11-001a: [5489] frame length in=112268 shift 0->1 write=56134 ret=0
```

No exposure write follows the shift change.
Processed image mean (RGB888, 1152x648): 61.2 (0.1 s) -> 95.6 (1.5 s).
Reported ExposureTime: 9993 us in both.

## Run 2: scripts/5489_photos.py (see compare.jpg, dmesg-photos.txt)

| frame duration | frame length (lines) | shift | image mean | reported ExposureTime |
|---|---|---|---|---|
| 0.1 s | 7484 | 0 | 61.0 | 9993 us |
| 0.8 s | 59877 | 0 | 61.0 | 9993 us |
| 1.5 s | 112268 | 1 | 95.5 | 9993 us |

The 0.8 s frame is longer but keeps shift 0, and the brightness does not change.
Only the change to shift 1 brightens the image, while the exposure register is
not rewritten. The image mean is gamma-encoded, so the ratio is not expected to
be exactly 2x.

`dmesg-photos.txt` also has lines from 722 s on. They come from using the camera
later with auto exposure on, and are not part of this run.

## Run 3: after the fix, scripts/5489_photos.py (see after-fix/)

```
[195.669705] imx708 11-001a: [5489] frame length in=112268 shift 0->1 write=56134 ret=0
[195.669869] imx708 11-001a: [5489] exposure lines=748 shift=1 write=374 ret=0
```

| frame duration | frame length (lines) | shift | image mean |
|---|---|---|---|
| 0.1 s | 7484 | 0 | 60.4 |
| 0.8 s | 59877 | 0 | 60.4 |
| 1.5 s | 112268 | 1 | 60.4 |

The exposure register is rewritten right after the shift change, and the 1.5 s
frame keeps the same brightness (95.5 before the fix). The room light was not
controlled between runs, so compare frames within a run.

## Run 4: shift up and down with the fix, scripts/5489_updown.py (see updown/)

Each step waits until the FrameDuration metadata reaches the target, then takes
the image and the metadata from the same request.

| frame duration | reported FrameDuration | shift | exposure write | image mean |
|---|---|---|---|---|
| 0.1 s | 99991 us | 0 | 748 | 60.1 |
| 1.5 s | 1499974 us | 1 | 374 | 60.3 |
| 3.0 s | 2999948 us | 2 | 187 | 60.3 |
| 1.5 s | 1499974 us | 1 | 374 | 60.3 |
| 0.1 s | 99991 us | 0 | 748 | 60.3 |

Every shift change, up and down, is followed by an exposure write of 748 >> shift.
Reported ExposureTime is 9993 us in every step. The first lines in `dmesg.txt`
(shift 2->0 at 1374 s) are from stream start: an earlier attempt at this test,
not kept, had left the shift at 2.
## Run 5: the same up/down steps without the fix (see updown-unfixed/)

Driver at a6ab2bd (debug logs only, no fix), srcversion 5E2CADE6C0B08479001BD4D.
Same script and controls as Run 4.

| frame duration | reported FrameDuration | shift | exposure write | image mean |
|---|---|---|---|---|
| 0.1 s | 99991 us | 0 | 748 (stream start) | 60.1 |
| 1.5 s | 1499974 us | 1 | none | 94.7 |
| 3.0 s | 2999948 us | 2 | none | 136.0 |
| 1.5 s | 1499974 us | 1 | none | 94.6 |
| 0.1 s | 99991 us | 0 | none | 60.2 |

No exposure write follows any shift change, so the register holds 748 for the
whole run and the effective exposure is 748, 1496, 2992, 1496 and 748 lines.
Coming down from shift 2 to 1 the image is still too bright. Back at shift 0 it
looks right only because the register still holds the value written at shift 0.
Reported ExposureTime is 9993 us in every step.

## Run 6: the patch as sent, scripts/5489_updown.py (see updown-final/)

Driver at 697d2b8 (upstream source plus the fix only, no debug logs), the same
file as in raspberrypi/linux#7876. srcversion FD7221475CC8C369637406C.

| frame duration | reported FrameDuration | image mean |
|---|---|---|
| 0.1 s | 99991 us | 63.9 |
| 1.5 s | 1499974 us | 64.0 |
| 3.0 s | 2999948 us | 64.1 |
| 1.5 s | 1499974 us | 64.1 |
| 0.1 s | 99991 us | 64.2 |

There are no `[5489]` lines in dmesg because the logs are gone. The camera was
moved between Run 5 and this run, so compare the five frames with each other.
A first attempt with the camera facing the floor gave 8.7 to 8.8 for all five
frames; those images were overwritten.
