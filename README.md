# imx708 long exposure shift — reproduction notes

Notes and scripts for reproducing
[raspberrypi/linux#5489](https://github.com/raspberrypi/linux/issues/5489)
("imx477 and imx708: changing long exposure shift doesn't rewrite exposure register")
on a Raspberry Pi 5, and for testing a fix.

The fix is submitted as
[raspberrypi/linux#7876](https://github.com/raspberrypi/linux/pull/7876).

## The issue

- Frame length (`0x0340`) and exposure (`0x0202`) are 16-bit registers, extended by a
  long exposure shift (`0x3100`).
- `imx708_set_frame_length()` recomputes the shift when `V4L2_CID_VBLANK` changes,
  but the exposure register is not rewritten with the new shift.
- If only VBLANK crosses the `0xFFFF` boundary, the effective exposure is off
  by 2x per shift step.
- Background: Dave Stevenson's reply on the imx258 long exposure patch
  ([linux-media, 2023-06-02](https://lore.kernel.org/all/20230530173000.3060865-15-dave.stevenson@raspberrypi.com/)).

## Setup

| | |
|---|---|
| Board | Raspberry Pi 5 (4GB) |
| Camera | Camera Module 3 Wide (IMX708), CAM1 |
| OS | Raspberry Pi OS (Debian trixie, arm64) |
| Kernel | `6.18.65+rpt-rpi-2712` (package `1:6.18.65-1+rpt1`, built 2026-11-27) |
| libcamera | `v0.8.0+rpt20261104` |
| Sensor modes | 1536x864 @ 120.13 fps (crop), 2304x1296 @ 56.03 fps, 4608x2592 @ 14.35 fps |
| v4l-utils | v4l2-ctl 1.30.1 |

## Driver source

`driver/` starts as the in-tree imx708 driver, unmodified, from raspberrypi/linux commit
`5eafcb4f` (the commit named in the 6.18.65 package changelog), committed here as `c3587a9`.
`imx708.c`, `ccs-pll.h` and `ccs/ccs-regs.h` are identical to `rpi-6.18.y` at `a7f95c2`
(the last imx708 change, #7605).

Later commits change `driver/imx708.c`:

- `a6ab2bd` adds `[5489]` debug logs to `imx708_set_exposure()` and
  `imx708_set_frame_length()`.
- `9988987` rewrites the exposure register in `imx708_set_frame_length()` when the
  shift changes (the second of the two fixes in Dave Stevenson's reply).
- `ea453f2` only removes trailing whitespace from a blank line.
- `697d2b8` drops the debug logs again, leaving only the fix.

`driver/imx708.c` is now the upstream source plus the fix, the same file as in the pull
request. Check out `ea453f2` to build the version with the `[5489]` debug logs.

## Build and load

Needs the kernel headers for the running kernel.

```
cd driver
make
sudo mkdir -p /lib/modules/$(uname -r)/updates
sudo cp imx708.ko /lib/modules/$(uname -r)/updates/
echo "override imx708 * updates" | sudo tee /etc/depmod.d/imx708-override.conf
sudo depmod -a
sudo reboot
```

After the reboot, `cat /sys/module/imx708/srcversion` should match
`modinfo -F srcversion driver/imx708.ko`.

## Results (2026-12-19)

Logs, images and tables are in [results/2026-12-19/notes.md](results/2026-12-19/notes.md).
All runs use the 2304x1296 mode with the exposure fixed at 10 ms; only the frame
duration changes.

- Reproduced. Going from a 0.1 s to a 1.5 s frame changes the shift from 0 to 1, and
  the exposure register is not rewritten. The image gets brighter (mean 61.0 -> 95.5)
  while libcamera still reports an exposure of 9993 us.
- Control: a 0.8 s frame keeps shift 0, and the brightness does not change (61.0).
- With the fix, the exposure register is rewritten right after the shift change
  (748 -> 374 lines), and the 0.1, 0.8 and 1.5 s frames have the same brightness (60.4).
- With the fix, stepping 0.1 -> 1.5 -> 3.0 -> 1.5 -> 0.1 s (shift 0 -> 1 -> 2 -> 1 -> 0)
  rewrites the exposure at every shift change in both directions (374, 187, 374, 748),
  and all five frames have the same brightness (60.1 to 60.3).
- Without the fix, the same steps give 60.1, 94.7, 136.0, 94.6 and 60.2, and no
  exposure write follows any shift change. Coming down from shift 2 to 1 the image
  is still too bright; back at shift 0 it looks right only because the register
  still holds the value written at shift 0.
- With exactly the patch in the pull request (no debug logs), the same steps give
  63.9 to 64.2. The camera was moved between this run and the ones above.

## Not tested

- imx477 (no hardware here).
- Writing the exposure at a higher shift and then going down (for example, starting
  at 1.5 s and switching to 0.1 s). Without the fix this should give a darker image.
- The first fix in Dave Stevenson's reply (computing the shift before the
  `pm_runtime_get_if_in_use()` check). At stream start in these runs, VBLANK was applied
  before EXPOSURE, so the ordering case did not come up.
- Real long exposures (an exposure time above about 0.88 s set together with the frame
  duration, e.g. `rpicam-still --shutter 2000000`), and auto exposure. Every run here
  uses a fixed 10 ms exposure.

## Scripts

- `scripts/5489_repro.py`: 0.1 s -> 1.5 s while streaming.
- `scripts/5489_photos.py`: 0.1, 0.8 and 1.5 s; saves one image each and `compare.jpg`.
- `scripts/5489_updown.py`: 0.1 -> 1.5 -> 3.0 -> 1.5 -> 0.1 s; waits for each frame
  duration to take effect before capturing.

## Note

An AI assistant (Claude) was used while working on this. The bug was reproduced and the
fix verified on the hardware above.

## License

Driver sources are GPL-2.0, taken from raspberrypi/linux.
