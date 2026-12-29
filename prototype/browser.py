"""Local Chromium smoke test, synthetic data only."""

import os, zipfile, io, json, csv
from pathlib import Path
from diagnostic_browser import exercise
from playwright.sync_api import sync_playwright, expect

out = Path(os.environ["EVIDENCE_DIR"])
url = "http://127.0.0.1:8534"


def check(page, width):
    page.set_default_timeout(14000)
    page.goto(url)

    def label(v):
        return page.get_by_text(v, exact=True)

    def edit(name, v):
        a = page.get_by_role("textbox", name=name).first
        a.fill(v)
        a.press("Control+Enter")
        settle()

    def settle():
        page.wait_for_timeout(850)
        page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden")
        assert not page.locator('[data-testid="stException"]').count()

    def save(name):
        with page.expect_download() as info:
            label(
                "Download "
                + ("reference spaces" if name == "reference" else "measured results")
            ).click()
        blob = info.value.path().read_bytes()
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            meta = json.loads(z.read("manifest.json"))
            data = list(csv.DictReader(io.StringIO(z.read("points.csv").decode())))
        return blob, meta, data

    build = label("Build and freeze")
    ref = label("Download reference spaces")
    meas = label("Download measured results")
    build.wait_for()
    settle()
    assert not meas.count() and not ref.count()
    svg = page.locator('svg[aria-label="Reference chromatogram"]')
    svg.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    svg.screenshot(path=str(out / f"chart-{width}.png"))
    build.click()
    ref.wait_for()
    settle()
    original, manifest, data = save("reference")
    assert len(data) == 66 and manifest["front"] == [1, 1, 0, 0]
    if width == 1366:
        (out / "reference.zip").write_bytes(original)
    good = "Name,P1,P2,P3,P4\nA,40,30,20,10\nB,0,0,50,50"
    edit("Measured samples", good)
    meas.wait_for()
    measured, meta, samples = save("measured")
    if width == 1366:
        (out / "measured.zip").write_bytes(measured)
    assert meta["revision"] == manifest["revision"] and len(samples) == 2
    assert float(samples[0]["Similarity"]) == 80 and samples[1]["SR"] == ""
    exercise(page, width, out, label, settle, save, original, measured)
    for i in range(3):
        graph = page.locator(".js-plotly-plot").nth(i)
        graph.scroll_into_view_if_needed()
        page.wait_for_timeout(450)
        assert graph.evaluate(
            """g=>[...g.querySelectorAll(".scatterlayer path.point")].some(p=>{const r=p.getBoundingClientRect(),a=g.getBoundingClientRect();return p.__data__.y===80 && r.width>12 && r.left>=a.left && r.right<=a.right})"""
        )
        graph.screenshot(path=str(out / f"space{i+1}-{width}.png"))
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert save("reference")[0] == original
    edit("Measured samples", good.split("\nB")[0].replace("40,30", "30,40"))
    assert len(save("measured")[2]) == 1 and save("reference")[0] == original
    for v in [good.replace("40", "unknown"), ""]:
        edit("Measured samples", v)
        meas.wait_for(state="hidden")
        assert save("reference")[0] == original
    edit("Measured samples", good)
    assert save("measured")[0] == measured
    print(
        width,
        "frozen reference identical through add, change, invalid, delete, recovery",
        flush=True,
    )
    edit("Measured samples", good + "\nC,25,25,25,25")
    assert len(save("measured")[2]) == 3 and save("reference")[0] == original
    for i in range(3):
        assert (
            page.locator(".js-plotly-plot")
            .nth(i)
            .evaluate(
                """g=>[...g.querySelectorAll(".scatterlayer path.point")].filter(p=>p.getBoundingClientRect().width>12).length===2"""
            )
        )
    other = page.context.browser.new_page()
    other.goto(url)
    other.get_by_text("Build and freeze", exact=True).wait_for()
    assert not other.get_by_text("Download reference spaces", exact=True).count()
    assert not other.get_by_text("Download measured results", exact=True).count()
    other.close()
    print(
        width,
        "two defined overlays, one undefined, isolated second session",
        flush=True,
    )
    slider = page.get_by_role("slider").first
    slider.press("ArrowRight")
    settle()
    assert save("reference")[0] == original
    svg.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    mark = svg.locator("circle").bounding_box()
    x = mark["x"] + mark["width"] / 2
    y = mark["y"] + mark["height"] / 2
    distance = svg.bounding_box()["width"] * 0.19
    if width == 390:
        client = page.context.new_cdp_session(page)

        def touch(kind, dx=0):
            client.send(
                "Input.dispatchTouchEvent",
                dict(
                    type=kind,
                    touchPoints=[] if kind == "touchEnd" else [dict(x=x + dx, y=y)],
                ),
            )

        touch("touchStart")
        for j in range(1, 9):
            touch("touchMove", j * distance / 8)
        page.wait_for_timeout(250)
        touch("touchEnd")
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + distance, y, steps=14)
        page.mouse.up()
    settle()
    print(
        width,
        "drag",
        page.get_by_role("spinbutton", name="Front / Tail").input_value(),
        flush=True,
    )
    assert not ref.count() and not meas.count()
    build.click()
    ref.wait_for()
    _, after, _ = save("reference")
    assert (
        after["revision"] != manifest["revision"]
        and after["front"] == [1, 1, 1, 0]
        and not meas.count()
    )
    cut = page.get_by_role("spinbutton", name="Front / Tail")
    cut.fill("2")
    cut.press("Enter")
    settle()
    assert not ref.count()
    build.click()
    ref.wait_for()
    assert save("reference")[1]["front"] == [1, 0, 0, 0]
    edit("Reference replicates", "Name,P1,P2,P3,P4\nS,1,2,3,4")
    assert not ref.count() and not meas.count()
    print(width, "drag, numeric tie, invalidation passed", flush=True)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium")
    for width in (1366, 390):
        page = b.new_page(
            viewport=dict(width=width, height=890), has_touch=width == 390
        )
        check(page, width)
        page.close()
    b.close()
