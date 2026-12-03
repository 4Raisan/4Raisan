"""Render the validated calendar snapshot as equal-sized raster panels."""
from io import BytesIO
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SIZE = {"width": 880, "height": 224}


def render(page, theme):
    page.emulate_media(color_scheme=theme)
    for source, name in (("stats", "stats-compact"), ("calendar", "calendar"), ("snake", "snake")):
        width = 220 if source == "stats" else SIZE["width"]
        page.set_viewport_size({**SIZE, "width": width})
        page.goto((ASSETS / (source + ".svg")).as_uri())
        page.locator("svg").evaluate("(e, width) => {e.style.width=width+'px'; e.style.height='224px'}", width)
        target = ASSETS / f"activity-{name}-{theme}"
        if source != "snake":
            page.screenshot(path=target.with_suffix(".png"), omit_background=True)
            continue
        duration = page.evaluate("""async () => {
            window.framesToSeek = document.getAnimations();
            await Promise.all(framesToSeek.map(async a => {a.pause(); await a.ready}));
            return Math.round(framesToSeek[0].effect.getTiming().duration);
        }""")
        frames = []
        step = 200
        for t in range(0, duration, step):
            page.evaluate("t => framesToSeek.forEach(a => a.currentTime=t)", t)
            with Image.open(BytesIO(page.screenshot(omit_background=True))) as frame:
                frames.append(frame.convert("RGBA"))
        timings = [min(step, duration - t) for t in range(0, duration, step)]
        frames[0].save(target.with_suffix(".webp"), save_all=True,
                       append_images=frames[1:], loop=0, duration=timings, lossless=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport=SIZE)
        for theme in ("light", "dark"):
            render(page, theme)
        browser.close()
