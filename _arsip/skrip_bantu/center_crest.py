from pathlib import Path
from PIL import Image, ImageChops

path = Path("static/img/crest.png")
backup = path.with_name("crest_backup.png")

if not backup.exists():
    backup.write_bytes(path.read_bytes())

img = Image.open(backup).convert("RGBA")

alpha_min = img.getchannel("A").getextrema()[0]
if alpha_min < 250:
    bbox = img.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox()
else:
    bg = Image.new("RGBA", img.size, img.getpixel((0, 0)))
    diff = ImageChops.difference(img.convert("RGB"), bg.convert("RGB")).convert("L")
    bbox = diff.point(lambda p: 255 if p > 25 else 0).getbbox()

if not bbox:
    raise SystemExit("Objek lambang tidak terdeteksi.")

cropped = img.crop(bbox)
w, h = cropped.size
side = int(max(w, h) * 1.12)  # margin simetris 6% di tiap sisi
bg_color = (0, 0, 0, 0) if alpha_min < 250 else img.getpixel((0, 0))

canvas = Image.new("RGBA", (side, side), bg_color)
canvas.paste(cropped, ((side - w) // 2, (side - h) // 2), cropped)
canvas.save(path)
print("Berhasil dirapikan:", path, canvas.size, "bbox awal:", bbox)