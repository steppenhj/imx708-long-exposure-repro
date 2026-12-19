#!/usr/bin/env python3
# 5489 재현: 노출은 10ms 고정, 프레임 길이만 0.1s -> 1.5s 로 바꾼다
import time
from picamera2 import Picamera2

def mean_of(picam2, n=3):
    vals = []
    for _ in range(n):
        img = picam2.capture_array("main")
        vals.append(round(float(img.mean()), 1))
    return vals

picam2 = Picamera2()
cfg = picam2.create_preview_configuration(
    main={"size": (1152, 648), "format": "RGB888"},
    raw={"size": (2304, 1296)})
picam2.configure(cfg)
picam2.set_controls({
    "AeEnable": False, "AwbEnable": False,
    "ExposureTime": 10000,            # 10 ms 고정
    "AnalogueGain": 1.0,
    "ColourGains": (1.5, 1.5),
    "FrameDurationLimits": (100000, 100000),   # 0.1 s
})
picam2.start()
time.sleep(2)
print("short 0.1s:", mean_of(picam2), picam2.capture_metadata()["ExposureTime"])

picam2.set_controls({"FrameDurationLimits": (1500000, 1500000)})  # 1.5 s
time.sleep(6)
print("long  1.5s:", mean_of(picam2), picam2.capture_metadata()["ExposureTime"])
picam2.stop()