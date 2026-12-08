import datetime
import io
import PIL.Image
import PIL.ImageDraw
import PIL.ImageFont
import requests


URL = "http://localhost:65535/led-image-viewer"

WIDTH = 256
HEIGHT = 32

BLACK = "#000000"
BLUE = "#0000FF"
CYAN = "#00FFFF"
GREEN = "#00FF00"
MAGENTA = "#FF00FF"
RED = "#FF0000"
WHITE = "#FFFFFF"
YELLOW = "#FFFF00"


now = datetime.datetime.now()

image = PIL.Image.new("RGB", (WIDTH, HEIGHT), BLACK)
draw = PIL.ImageDraw.Draw(image)
draw.fontmode = "1"

large = PIL.ImageFont.load_default(size=28)
medium = PIL.ImageFont.load_default(size=13)
small = PIL.ImageFont.load_default(size=10)

# Time
draw.text(
    (4, 5),
    now.strftime("%H:%M"),
    font=large,
    fill=MAGENTA,
    anchor="lt",
)

# Day of the week
draw.text(
    (100, 4),
    now.strftime("%A").upper(),
    font=small,
    fill=CYAN,
    anchor="lt",
)

# Date
draw.text(
    (100, 17),
    now.strftime("%d %B %Y").upper(),
    font=medium,
    fill=WHITE,
    anchor="lt",
)

# Heart
heart = [
    "01100110",
    "11111111",
    "11111111",
    "11111111",
    "01111110",
    "00111100",
    "00011000",
]

for y, row in enumerate(heart):
    for x, pixel in enumerate(row):
        if pixel == "1":
            draw.rectangle(
                (234 + x * 2, 9 + y * 2,
                 235 + x * 2, 10 + y * 2),
                fill=MAGENTA,
            )

# Save the original image
image.save("dashboard.png")

# Save the enlarged preview
image.resize(
    (WIDTH * 4, HEIGHT * 4),
    PIL.Image.Resampling.NEAREST,
).save("dashboard-preview.png")

# Send the image to Bonnie
buffer = io.BytesIO()
image.save(buffer, format="PNG")

response = requests.post(
    URL,
    headers={"Content-Type": "image/png"},
    data=buffer.getvalue(),
    timeout=10,
)

response.raise_for_status()

