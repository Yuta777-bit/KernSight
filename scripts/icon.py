from PIL import Image, ImageDraw

img = Image.new("RGBA", (256, 256), "#0B0B0D")
draw = ImageDraw.Draw(img)
for coords, color in [
    ([(6, 6), (18, 6), (18, 58), (6, 58)], "#DC2626"),
    ([(22, 27), (43, 6), (59, 6), (33, 32), (59, 58), (43, 58), (22, 37)], "#DC2626"),
    ([(44, 32), (52, 24), (60, 32), (52, 40)], "#F5F5F5"),
]:
    draw.polygon([(x * 4, y * 4) for x, y in coords], fill=color)
img.save("packaging/windows/k.ico")
