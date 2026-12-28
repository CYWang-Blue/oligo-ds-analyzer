"""Exercise the standalone UI and compare rendered SVG markers to exported values."""

import csv, io, json, os, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(os.environ["EVIDENCE_DIR"])
# Inspect actual Plotly SVG nodes, not just the trace data. Include identities
# even where the browser paints multiple points at exactly the same location.
inspect_svg = """g=>{
const l=g._fullLayout, x=l.xaxis,y=l.yaxis,b=g.getBoundingClientRect();
const nodes=[...g.querySelectorAll('.scatterlayer path.point')];
return {x:x.range,y:y.range,type:x.type,zoom:g._context.scrollZoom,drag:l.dragmode,
 width:b.width,height:b.height,revision:l.uirevision,points:nodes.map(node=>{
 const d=node.__data__,r=node.getBoundingClientRect(),s=getComputedStyle(node);
 const cx=r.left+r.width/2-b.left-x._offset,cy=r.top+r.height/2-b.top-y._offset;
 const t=d.trace||d.data?.trace||node.closest('.trace').__data__[0].trace;
 return {id:t.hovertext[d.i],x:d.x,y:d.y,cx,cy,
 visible:s.display!=='none' && s.visibility==='visible' && +s.opacity>0 &&
 r.width>0 && r.height>0 && r.left>=b.left+x._offset-1 &&
 r.right<=b.left+x._offset+x._length+1 && r.top>=b.top+y._offset-1 &&
 r.bottom<=b.top+y._offset+y._length+1,
 error:Math.max(Math.abs(cx-x.c2p(d.x)),Math.abs(cy-y.c2p(d.y)))}
 })}}
"""


def text_row(values):
    return "\n".join(
        f"P{i+1},25,{v},{int(i<2)},{i+1},0.22,1" for i, v in enumerate(values)
    )


def check(page, width):
    page.set_default_timeout(60000)
    page.goto("http://127.0.0.1:" + os.environ.get("SMOKE_PORT", "8501"))
    download = page.get_by_text("Download run", exact=True)
    download.wait_for()
    chart = page.locator(".js-plotly-plot").first
    box = page.get_by_role("textbox", name="Peak inputs").first

    def settle():
        page.wait_for_timeout(650)
        page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden")

    def apply(values):
        value = text_row(values)
        box.fill(value)
        page.get_by_text("Apply peak inputs", exact=True).click()
        settle()
        expect(box).to_have_value(value)

    def capture(case):
        download.wait_for()
        settle()
        chart.scroll_into_view_if_needed()
        page.mouse.move(1, 1)
        page.wait_for_timeout(350)
        report = chart.evaluate(inspect_svg)
        path = out / f"{width}-{case}"
        path.with_suffix(".json").write_text(json.dumps(report, indent=2))
        chart.screenshot(path=str(path.with_suffix(".png")))
        assert not report["zoom"] and not report["drag"]
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        with page.expect_download() as info:
            download.click()
        with zipfile.ZipFile(info.value.path()) as z:
            rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
            cfg = json.loads(z.read("settings.json"))
            raw = z.read("results.csv")
        expected = {r["Point"]: r for r in rows if r["S/R"]}
        assert len(expected) == len(report["points"])
        for point in report["points"]:
            r = expected.pop(point["id"])
            assert point["visible"] and point["error"] < 2, point
            assert abs(float(r["S/R"]) - point["x"]) <= 1e-12 * point["x"]
            assert abs(float(r["Similarity %"]) - point["y"]) < 1e-10
        assert not expected
        print(
            width,
            case,
            len(report["points"]),
            "rendered",
            report["x"],
            report["y"],
            flush=True,
        )
        return report, cfg, rows, raw

    initial, _, _, _ = capture("overlap")

    def zoom():
        chart.scroll_into_view_if_needed()
        chart.hover()
        chart.locator('[data-title="Zoom in"]').click()
        page.wait_for_timeout(600)
        return chart.evaluate("g=>g._fullLayout.xaxis.range")

    assert zoom() != initial["x"]
    apply([40, 30, 20, 10])
    page.get_by_text(
        "Measured 0.0 · S/R 0.714286 · Similarity 80%", exact=True
    ).first.wait_for()
    measured, _, rows, raw = capture("measured")
    assert float(rows[1]["Similarity %"]) == 80
    assert measured["revision"] != initial["revision"]
    assert zoom() != measured["x"]
    page.get_by_text("Reset chart view", exact=True).click()
    settle()
    reset, _, _, rerun = capture("reset")
    assert reset["x"] == measured["x"] and raw == rerun
    if width == 390:
        page.get_by_text("Compact peak view", exact=True).click()
        page.get_by_text("Inspect point", exact=True).wait_for()
        page.get_by_text("Inspect point", exact=True).scroll_into_view_if_needed()
        page.get_by_text("Inspect point", exact=True).locator(
            "xpath=ancestor::details"
        ).screenshot(path=str(out / "compact.png"))
    if width != 768:
        apply(["1e-20", 0, 50, 50])
        extreme, _, _, _ = capture("extreme")
        assert extreme["type"] == "log"
        apply([0, 0, 50, 50])
        page.get_by_text("Undefined S/R ·", exact=False).first.wait_for()
        _, cfg, rows, zero = capture("undefined")
        assert rows[1]["S/R"] == "" and cfg["inputs"][0][2] == "0"
        apply(["removed", 0, 50, 50])
        _, cfg, _, removed = capture("removed")
        assert cfg["inputs"][0][2] == "removed" and zero == removed
        for bad in ["-1", "unknown", ""]:
            apply([40, bad, 20, 10])
            page.get_by_text("Row 2 · Measured", exact=False).wait_for()
            page.get_by_text("Previous valid run only", exact=False).wait_for()
            download.wait_for(state="hidden")
            expect(page.locator(".js-plotly-plot")).to_have_count(0)
        apply([40, 30, 20, 10])
        assert capture("recovery")[-1] == raw
        print(
            width, "draft errors blocked, recovered identical seed 42 CSV", flush=True
        )


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True)
    for width in (390, 768, 1366):
        page = browser.new_page(viewport={"width": width, "height": 900})
        check(page, width)
        page.close()
    browser.close()
