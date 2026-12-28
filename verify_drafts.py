"""Exercise nondefault recovery with Chromium on the standalone service."""

import json, os, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def check(page):
    page.goto("http://127.0.0.1:8501")
    btn = page.get_by_text("Download run", exact=True)
    btn.wait_for()

    def settle():
        page.wait_for_timeout(950)
        page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden")

    def choose(label, option):
        c = page.get_by_role("combobox", name=label, exact=True)
        c.evaluate("e=>e.scrollIntoView({block:'center'})")
        page.wait_for_timeout(750)
        c.click()
        page.get_by_role("option", name=option, exact=True).click()
        settle()

    def edit(c, value):
        c.fill(value)
        c.press("Control+Enter" if c.get_attribute("type") != "number" else "Enter")
        settle()

    def download(name):
        page.get_by_text("Export ready ·", exact=False).wait_for()
        with page.expect_download() as info:
            btn.click()
        info.value.save_as(Path(os.environ["EVIDENCE_DIR"]) / (name + ".zip"))
        settle()
        with zipfile.ZipFile(info.value.path()) as z:
            return {k: z.read(k) for k in z.namelist()}

    def invalid(field):
        page.get_by_text("Row 2 · " + field, exact=False).wait_for()
        btn.wait_for(state="hidden")
        expect(page.locator(".js-plotly-plot")).to_have_count(0)

    choose("Frozen reference partition", "Count halves")
    page.get_by_text("3 · Depletion & transfer", exact=True).click()
    settle()
    choose("Change", "Transfer / compensate")
    edit(
        page.get_by_role("textbox", name="Change vector").first,
        "P1,-2\nP2,0\nP3,2\nP4,0",
    )
    seed = page.get_by_role("spinbutton", name="Seed")
    seed.fill("87")
    seed.press("Enter")
    settle()
    box = page.get_by_role("textbox", name="Peak inputs").first
    rows = box.input_value().splitlines()
    rows[1] = "P2,25,25,,2,0.22,bad"
    good = "\n".join(rows)
    edit(box, good)
    before = download("draft-before")
    cfg = json.loads(before["settings.json"])
    assert (
        cfg["seed"] == 87
        and cfg["partition"] == "Count halves"
        and cfg["vector"] == [-2, 0, 2, 0]
        and cfg["inputs"][1][-1] == "bad"
    )
    choose("Variation source", "Per-peak RSD")
    invalid("RSD")
    choose("Variation source", "Uniform RSD")
    choose("Frozen reference partition", "Manual")
    invalid("Early")
    choose("Frozen reference partition", "Count halves")
    edit(box, good.replace("P2,25,25", "P2,25,-1"))
    invalid("Measured")
    edit(box, good)
    assert before == download("draft-after")
    print(
        "Seed 87, transfer, Count halves, unused fields, RSD/Early/Measured blocked, all ZIP payloads identical"
    )


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True)
    check(b.new_page(viewport={"width": 1366, "height": 900}))
    b.close()
