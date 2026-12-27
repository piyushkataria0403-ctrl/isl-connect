"""Optional Chromium smoke test. Uses generated devices and stub inference."""
import os
import sys
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from unittest.mock import Mock

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from local_speech import Backend, LocalServer

model = Mock()
model.transcribe.return_value = ([SimpleNamespace(text="लगे लगे लगे लगे")], SimpleNamespace(language="en", language_probability=.95))
backend = Backend({"hi": "hi", "en": "en"}, lambda _: model)
with LocalServer(backend) as server, sync_playwright() as playwright:
    server.vision = True
    Thread(target=server.serve_forever, daemon=True).start()
    browser = playwright.chromium.launch(
        executable_path=os.getenv("CHROME_BIN"),
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    page = browser.new_page()
    origin = "http://" + server.host
    errors, urls = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: urls.append(req.url))
    page.on("dialog", lambda dialog: dialog.accept())
    page.set_default_timeout(9000)
    page.goto(origin)
    click = page.click
    def check_widths():
        for width in (320, 360, 390, 768, 901, 1024, 1366):
            page.set_viewport_size({"width": width, "height": 800})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width

    check_widths()
    page.locator("#camera").focus()
    page.keyboard.press("Enter")
    page.wait_for_selector("#cameraStop")
    page.wait_for_selector("#hands")
    assert page.inner_text("#cameraStatus").startswith("0 hands")
    assert page.locator("#cameraStop:focus").count() == 1
    check_widths()
    page.keyboard.press("Enter")
    assert page.locator("#camera:focus").count() == 1
    assert not page.is_visible("#samples")
    assert page.evaluate("document.querySelector('#video').srcObject === null")
    assert page.locator("#wave i").count() == 17

    def record():
        click("#mic")
        page.get_by_text("Microphone on", exact=True).wait_for()
        page.wait_for_timeout(1100)
        click("#mic")

    assert page.locator("#language").count() == 0
    for value, lang in [("hi", "hi"), ("en", None), ("ur", "hi")]:
        model.transcribe.return_value[1].language = value
        record()
        page.wait_for_selector("#draft")
        assert "repetition" in page.inner_text("#status")
        assert model.transcribe.call_args.kwargs["language"] == lang
        assert page.locator(".message").count() == 0
        click("#discard")
    page.route("**/speech/*", lambda route: route.fulfill(status=503), times=1)
    record()
    page.wait_for_selector("#retry")
    click("#retry")
    page.wait_for_selector("#draft")
    page.fill("#draft", "Reviewed")
    click("#confirm")
    click("#type")
    assert page.locator("#draft:focus").count() == 1
    page.fill("#draft", "नमस्ते " + "x" * 500)
    check_widths()
    page.fill("#draft", "Typed")
    click("#confirm")
    assert page.locator(".message p").all_text_contents() == ["Reviewed", "Typed"]
    click("#size")
    check_widths()
    pending = []
    page.route("**/speech/*", lambda route: pending.append(route))
    record()
    page.wait_for_timeout(500)
    assert pending
    click("#mic")
    pending[0].fulfill(json={"draft": "late", "warnings": []})
    page.wait_for_timeout(300)
    assert not page.is_visible("#draft")
    click("#end")
    assert page.locator(".message").count() == 0
    assert all(url.startswith(origin + "/") for url in urls)
    assert not errors, errors
    print("V5 smoke passed")
    browser.close()
    server.shutdown()
