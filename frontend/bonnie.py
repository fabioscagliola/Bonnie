
import requests
import streamlit


BONNIE_URL = "http://localhost:65535"

MODES = {
    "dash": "Dashboard",
    "pict": "Picture",
    "qotd": "Quote of the day",
    "text": "Custom text",
    "void": "Clear display",
    "xmas": "Christmas",
}

ICONS = {
    "dash": ":material/dashboard:",
    "pict": ":material/image:",
    "qotd": ":material/format_quote:",
    "text": ":material/chat:",
    "void": ":material/power_settings_new:",
    "xmas": ":material/park:",
}

def post(next_mode, **kwargs):
    try:
        response = requests.post(
            url=f"{BONNIE_URL}/{next_mode}",
            timeout=40,
            **kwargs,
        )
        response.raise_for_status()
        return True

    except requests.RequestException as e:
        streamlit.error(f"Something went wrong! {e}")
        return False


streamlit.set_page_config(
    page_title="Bonnie",
    page_icon="assets/logo.svg",
    menu_items={
        "About": (
            "# Bonnie\n\n"
            "A Raspberry Pi web app for displaying "
            "messages and graphics on LED matrices\n\n"
            "© 2026 Fabio Scagliola"
        ),
    },
)

streamlit.logo(image="assets/logo.svg", size="large")
streamlit.title("Bonnie")


if "panel" not in streamlit.session_state:
    streamlit.session_state.panel = None


# Retrieve the current mode
try:
    response = requests.get(
        url=f"{BONNIE_URL}/mode",
        timeout=5,
    )
    response.raise_for_status()
    mode = response.json()["mode"]

except requests.RequestException as e:
    streamlit.error(f"Bonnie is not responding! {e}")
    streamlit.stop()


streamlit.caption(
    f"Currently displaying: {MODES.get(mode, mode)}"
)

# Mode selection
for i in range(0, len(MODES), 2):
    columns = streamlit.columns(2)

    for column, next_mode in zip(columns, list(MODES)[i:i + 2]):
        if column.button(
            MODES[next_mode],
            icon=ICONS[next_mode],
            key=f"mode_{next_mode}",
            type="primary" if mode == next_mode else "secondary",
            width="stretch",
        ):
            if next_mode in ("text", "pict"):
                streamlit.session_state.panel = next_mode
            else:
                if post(next_mode):
                    streamlit.session_state.panel = None
                    streamlit.rerun()


# Custom text
if streamlit.session_state.panel == "text":
    streamlit.divider()
    streamlit.subheader("Custom text")

    with streamlit.form("text_form"):
        color = streamlit.color_picker("Color", "#FFFFFF")
        disable_scrolling = streamlit.checkbox("Disable scrolling")
        text = streamlit.text_area("Text", height=150)

        submit = streamlit.form_submit_button(
            "Display",
            width="stretch",
        )

    if submit:
        if not text.strip():
            streamlit.error("What text?!")
        else:
            rgb = ",".join(
                str(x) for x in bytes.fromhex(color[1:])
            )

            if post(
                "text",
                json={
                    "text": text,
                    "disable_scrolling": disable_scrolling,
                    "color": rgb,
                },
            ):
                streamlit.rerun()


# Picture
if streamlit.session_state.panel == "pict":
    streamlit.divider()
    streamlit.subheader("Picture")

    with streamlit.form("pict_form"):
        image = streamlit.file_uploader(
            "Select a 256 × 32 PNG",
            type=["png"],
        )

        submit = streamlit.form_submit_button(
            "Display",
            width="stretch",
        )

    if submit:
        if image is None:
            streamlit.error("What image?!")
        else:
            if post(
                "pict",
                headers={"Content-Type": "image/png"},
                data=image.getvalue(),
            ):
                streamlit.rerun()
