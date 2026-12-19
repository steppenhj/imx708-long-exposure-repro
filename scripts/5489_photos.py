#!/usr/bin/env python3
# 5489 사진: 노출 10ms 고정, 프레임 길이만 0.1 / 0.8 / 1.5초로 바꿔 한 장씩 찍는다
import time
from picamera2 import Picamera2
from PIL import Image, ImageDraw

steps = [(100000, "0.1s_shift0"), (800000, "0.8s_shift0"), (1500000, "1.5s_shift1")]

picam2 = Picamera2()
cfg = picam2.create_preview_configuration(
    main={"size": (1152, 648), "format": "RGB888"},
    raw={"size": (2304, 1296)})
picam2.configure(cfg)
picam2.set_controls({
    "AeEnable": False, "AwbEnable": False,
    "ExposureTime": 10000, "AnalogueGain": 1.0,
    "ColourGains": (1.5, 1.5),
    "FrameDurationLimits": (100000, 100000),
})
picam2.start()

files = []
for dur, name in steps:
    picam2.set_controls({"FrameDurationLimits": (dur, dur)})
    time.sleep(dur / 1e6 * 5 + 1)          # 새 프레임 길이가 자리 잡을 때까지
    img = picam2.capture_array("main")
    meta = picam2.capture_metadata()
    fname = f"{name}.jpg"
    Image.fromarray(img[:, :, ::-1]).save(fname)   # RGB888 배열은 BGR 순서라 뒤집어 저장
    files.append(fname)
    print(f"{name}: mean={img.mean():.1f} exposure_us={meta['ExposureTime']}")
picam2.stop()

# 세 장을 나란히 붙이고 위에 이름을 적는다
ims = [Image.open(f) for f in files]
w, h = ims[0].size
out = Image.new("RGB", (w * len(ims), h))
draw = ImageDraw.Draw(out)
for i, (im, f) in enumerate(zip(ims, files)):
    out.paste(im, (w * i, 0))
    draw.text((w * i + 10, 10), f.replace(".jpg", ""), fill=(255, 0, 0))
out.save("compare.jpg")
print("saved:", files + ["compare.jpg"])