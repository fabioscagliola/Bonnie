
import atexit
import fastapi
import io
import pathlib
import PIL.Image
import pydantic
import subprocess
import sys
import threading


PATH = "/home/fabio/Documents/GitHub/hzeller/rpi-rgb-led-matrix"

LEDS = [
    "--led-chain=4",
    "--led-cols=64",
    "--led-drop-priv-user=fabio",
    "--led-gpio-mapping=adafruit-hat",
    "--led-rows=32",
]


bonnie = fastapi.FastAPI()
lock = threading.Lock()
mode = "dash"
proc = None


class Incoming(pydantic.BaseModel):
    text: str
    disable_scrolling: bool = False
    color: str = "255,255,255"


def stop():
    global proc, mode

    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    mode = "void"
    proc = None


def start(command, next_mode, data=None):
    global proc, mode

    try:
        proc = subprocess.Popen(
            command,
            cwd=PATH,
            stdin=subprocess.PIPE if data is not None else None,
        )

        if data is not None:
            with proc.stdin:
                proc.stdin.write(data)

    except OSError as e:
        stop()
        raise fastapi.HTTPException(status_code=500, detail=str(e))

    mode = next_mode


def text_command(incoming: Incoming) -> list[str]:
    if not incoming.text.strip():
        raise fastapi.HTTPException(status_code=400, detail="What text?!")

    try:
        rgb = [int(x) for x in incoming.color.split(",")]
        if len(rgb) != 3 or any(x < 0 or x > 255 for x in rgb):
            raise ValueError
    except ValueError:
        raise fastapi.HTTPException(status_code=400, detail="What color?!")

    command = [
        "./utils/text-scroller",
        *LEDS,
        "-f", "fonts/10x20.bdf",
        "-y", "6",
        "-C", ",".join(map(str, rgb)),
    ]

    if incoming.disable_scrolling:
        x = (256 - len(incoming.text) * 10) // 2
        command.extend(["-s", "0", "-x", str(x)])

    command.append(incoming.text)

    return command


atexit.register(stop)


@bonnie.get("/mode")
def get_mode():
    with lock:
        return {"mode": mode}


@bonnie.post("/dash")
def dash() -> fastapi.Response:
    global mode

    with lock:
        stop()
        mode = "dash"

    script = pathlib.Path(__file__).resolve().parent / "dashbonnie.py"

    try:
        subprocess.run(
            [sys.executable, str(script)],
            cwd=script.parent,
            check=True,
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise fastapi.HTTPException(status_code=500, detail=str(e))

    return fastapi.Response(status_code=200)


@bonnie.post("/dash/update")
def dash_update(
    incoming: bytes = fastapi.Body(..., media_type="image/png"),
) -> fastapi.Response:
    with lock:
        if mode != "dash":
            return fastapi.Response(status_code=200)

        try:
            with PIL.Image.open(io.BytesIO(incoming)) as pict:
                if pict.format != "PNG" or pict.size != (256, 32):
                    raise ValueError
                buffer = io.BytesIO()
                pict.convert("RGB").save(buffer, format="PNG")
        except (OSError, ValueError, PIL.Image.DecompressionBombError):
            raise fastapi.HTTPException(status_code=400, detail="What image?!")

        command = [
            "./utils/led-image-viewer",
            *LEDS,
            "-f",
            "png:-",
        ]

        stop()
        start(command, "dash", buffer.getvalue())

    return fastapi.Response(status_code=200)


@bonnie.post("/pict")
def pict(
    incoming: bytes = fastapi.Body(..., media_type="image/png"),
) -> fastapi.Response:
    try:
        with PIL.Image.open(io.BytesIO(incoming)) as pict:
            if pict.format != "PNG" or pict.size != (256, 32):
                raise ValueError
            image = pict.convert("RGB")
    except (OSError, ValueError, PIL.Image.DecompressionBombError):
        raise fastapi.HTTPException(status_code=400, detail="What image?!")

    command = [
        "./utils/led-image-viewer",
        *LEDS,
        "-f",
        "bonnie.png",
    ]

    with lock:
        stop()

        try:
            image.save(f"{PATH}/bonnie.png")
        except OSError as e:
            raise fastapi.HTTPException(status_code=500, detail=str(e))

        start(command, "pict")

    return fastapi.Response(status_code=200)


@bonnie.post("/qotd")
def qotd() -> fastapi.Response:
    global mode

    with lock:
        stop()
        mode = "qotd"

    script = pathlib.Path(__file__).resolve().parent / "quote_of_the_day" / "quote_of_the_day.py"

    try:
        subprocess.run(
            [sys.executable, str(script)],
            cwd=script.parent,
            check=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise fastapi.HTTPException(status_code=500, detail=str(e))

    return fastapi.Response(status_code=200)


@bonnie.post("/qotd/update")
def qotd_update(incoming: Incoming) -> fastapi.Response:
    with lock:
        if mode != "qotd":
            return fastapi.Response(status_code=200)

        command = text_command(incoming)

        stop()
        start(command, "qotd")

    return fastapi.Response(status_code=200)


@bonnie.post("/text")
def text(incoming: Incoming) -> fastapi.Response:
    command = text_command(incoming)

    with lock:
        stop()
        start(command, "text")

    return fastapi.Response(status_code=200)


@bonnie.post("/void")
def void() -> fastapi.Response:
    with lock:
        stop()

    return fastapi.Response(status_code=200)


@bonnie.post("/xmas")
def xmas() -> fastapi.Response:
    images = [
        pathlib.Path(__file__).resolve().parent / "assets" / f"xmas{i:02}.png"
        for i in range(1, 5)
    ]

    command = [
        "./utils/led-image-viewer",
        *LEDS,
        "-f",
        "-w5",
        *[str(image) for image in images],
    ]

    with lock:
        stop()
        start(command, "xmas")

    return fastapi.Response(status_code=200)

