# 2026-12-19 reproduction (Raspberry Pi 5, kernel 6.18.65+rpt-rpi-2712)

Driver: `driver/imx708.c` at a6ab2bd (upstream source plus two `[5489]` debug logs only).
Module loaded from `updates/` (srcversion 5E2CADE6C0B08479001BD4D).
Mode: 2304x1296 (line time about 13.4 us, 0xFFFF lines about 0.88 s).
Fixed controls: AeEnable=False, AwbEnable=False, ExposureTime=10000 us,
AnalogueGain=1.0, ColourGains=(1.5, 1.5).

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