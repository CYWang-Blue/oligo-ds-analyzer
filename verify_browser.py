from playwright.sync_api import sync_playwright
import zipfile, csv, io, time

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True)
    for w in (1366, 390):
        page = b.new_page(viewport=dict(width=w, height=850))
        page.set_default_timeout(45000)
        t = time.monotonic()
        page.goto("http://127.0.0.1:8501")
        btn = page.get_by_text("Download run", exact=True)
        btn.wait_for()
        print(
            w,
            round(time.monotonic() - t, 2),
            page.evaluate("document.documentElement.scrollWidth"),
        )
        page.get_by_text("3 · Depletion & transfer", exact=True).click()
        page.get_by_text("Draw · n=30", exact=True).wait_for()
        with page.expect_download() as info:
            btn.click()
        z = zipfile.ZipFile(info.value.path())
        rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
        print(z.namelist(), len(rows))
        assert len(rows) == 37
        assert all(
            abs(sum(float(v) for k, v in r.items() if k.startswith("Area_")) - 100)
            < 1e-9
            for r in rows
        )
        assert page.evaluate("document.documentElement.scrollWidth") <= w
        page.get_by_text("Reset synthetic example", exact=True).click()
        page.get_by_text("Reference draw · n=6", exact=True).wait_for()
        page.close()
    b.close()
