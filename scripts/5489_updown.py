#!/usr/bin/env python3
"""Step the frame duration up and down with a fixed exposure (raspberrypi/linux #5489).

The exposure is fixed at 10 ms and only the frame duration changes, so the
long exposure shift goes 0 -> 1 -> 2 -> 1 -> 0 in the 2304x1296 mode. If the
driver keeps the exposure register in step with the shift, every image has
the same brightness.
"""

import time

import numpy as np
from PIL import Image, ImageDraw
from picamera2 import Picamera2

RAW_SIZE = (2304, 1296)
MAIN_SIZE = (1152, 648)
EXPOSURE_US = 10000

# (frame duration in microseconds, label)
STEPS = [
    (100_000, "1_0.1s"),
    (1_500_000, "2_1.5s"),
    (3_000_000, "3_3.0s"),
    (1_500_000, "4_1.5s"),
    (100_000, "5_0.1s"),
]


def wait_for_frame_duration(picam2, target_us, tolerance_us=1000, timeout_s=60):
    """Return once frames are being produced at target_us."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        metadata = picam2.capture_metadata()
        if abs(metadata["FrameDuration"] - target_us) <= tolerance_us:
            return
    raise TimeoutError(f"frame duration did not reach {target_us} us")


def capture_step(picam2, label):
    """Capture one frame; return its image, metadata and mean brightness."""
    request = picam2.capture_request()
    try:
        image = request.make_image("main")
        metadata = request.get_metadata()
    finally:
        request.release()
    brightness = float(np.asarray(image).mean())
    image.save(f"updown_{label}.jpg")
    return image, metadata, brightness


def save_contact_sheet(images, labels, path):
    width, height = images[0].size
    sheet = Image.new("RGB", (width * len(images), height))
    draw = ImageDraw.Draw(sheet)
    for i, (image, label) in enumerate(zip(images, labels)):
        sheet.paste(image, (width * i, 0))
        draw.text((width * i + 10, 10), label, fill=(255, 0, 0))
    sheet.save(path)


def main():
    picam2 = Picamera2()
    config = picam2.create_preview_configuration(
        main={"size": MAIN_SIZE, "format": "RGB888"},
        raw={"size": RAW_SIZE},
    )
    picam2.configure(config)
    picam2.set_controls({
        "AeEnable": False,
        "AwbEnable": False,
        "ExposureTime": EXPOSURE_US,
        "AnalogueGain": 1.0,
        "ColourGains": (1.5, 1.5),
        "FrameDurationLimits": (STEPS[0][0], STEPS[0][0]),
    })
    picam2.start()

    images, labels = [], []
    try:
        for duration_us, label in STEPS:
            picam2.set_controls({"FrameDurationLimits": (duration_us, duration_us)})
            wait_for_frame_duration(picam2, duration_us)
            image, metadata, brightness = capture_step(picam2, label)
            images.append(image)
            labels.append(label)
            print(f"{label}: mean={brightness:.1f} "
                  f"frame_us={metadata['FrameDuration']} "
                  f"exposure_us={metadata['ExposureTime']}")
    finally:
        picam2.stop()

    save_contact_sheet(images, labels, "updown_compare.jpg")
    print("saved updown_*.jpg and updown_compare.jpg")


if __name__ == "__main__":
    main()