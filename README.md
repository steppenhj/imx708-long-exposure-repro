# imx708 long exposure shift — reproduction notes

Notes and scripts for reproducing
[raspberrypi/linux#5489](https://github.com/raspberrypi/linux/issues/5489)
("imx477 and imx708: changing long exposure shift doesn't rewrite exposure register")
on a Raspberry Pi 5.

## The issue

- Frame length (`0x0340`) and exposure (`0x0202`) are 16-bit registers, extended by a
  long exposure shift (`0x3100`).
- `imx708_set_frame_length()` recomputes the shift when `V4L2_CID_VBLANK` changes,
  but the exposure register is not rewritten with the new shift.
- If only VBLANK crosses the `0xFFFF` boundary, the effective exposure should be off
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

`driver/` holds the in-tree imx708 driver, unmodified, from raspberrypi/linux commit
`5eafcb4f` (the commit named in the 6.18.65 package changelog).
`imx708.c`, `ccs-pll.h` and `ccs/ccs-regs.h` are identical to `rpi-6.18.y` at `a7f95c2`
(the last imx708 change, #7605).

## Plan

1. Add debug logs: control order, frame length / shift writes, exposure writes.
2. Keep exposure at 10 ms and switch frame duration between 0.1 s and 1.0 s
   (shift 0 ↔ 1) while streaming; compare raw frame brightness and the logs.
   In the 1536x864 mode the line time is ~9.21 µs (120.13 fps at 864 + 40 lines),
   so a 0xFFFF frame length is ~0.60 s.
3. Check the stream-start case (VBLANK vs EXPOSURE order).
4. Test the fix suggested in the issue.

## Status

Work in progress. Baseline only; nothing reproduced yet.

## License

Driver sources are GPL-2.0, taken from raspberrypi/linux.
