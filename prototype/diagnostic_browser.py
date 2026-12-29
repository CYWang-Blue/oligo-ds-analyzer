"""Run from the shared v2 browser test with its active, frozen session."""

import json


def exercise(page, width, out, label, settle, save, original, measured):
    label("Show separate diagnostics").click()
    settle()
    cut = page.get_by_role("spinbutton", name="Sensitivity ±RT")

    def set_value(w, value):
        w.fill(value)
        w.press("Enter")
        settle()

    def export():
        with page.expect_download() as info:
            label("Download diagnostics").click()
        return info.value.path().read_bytes()

    assert len(json.loads(export())["partitions"]) == 1
    set_value(cut, "1.5")
    data = export()
    r = json.loads(data)
    assert len(r["partitions"]) == 4 and r["loo"][0]["loo_similarity"] == 98
    if width == 1366:
        (out / "diagnostics.json").write_bytes(data)
    else:
        assert data == (out / "diagnostics.json").read_bytes()
    for key, title in [
        ("boundary", "What if the RT boundary moves?"),
        ("support", "Leave one reference row out"),
    ]:
        page.get_by_role("heading", name=title).evaluate(
            'e=>{e.style.scrollMarginTop="68px";e.scrollIntoView({block:"start"})}'
        )
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / f"{key}-{width}.png"))
    label("Adjust display flags").click()
    set_value(page.get_by_role("spinbutton", name="High row / mean ratio"), "1.03")
    assert "high ratio" in json.loads(export())["peaks"][0]["flags"]
    assert save("reference")[0] == original and save("measured")[0] == measured
    set_value(cut, "2000")
    label("Download diagnostics").wait_for(state="hidden")
    assert save("reference")[0] == original and save("measured")[0] == measured
    label("Show separate diagnostics").click()
    settle()
    print(
        width, "LOO, ±RT, flags and invalid tolerance preserved both ZIPs", flush=True
    )
