import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from ui_apple import IOS_MOCK
OUT = "/workspace/stishsits-ios-1205/repo/mobile/store/app-store/screenshots"
SIZES = {"6.9in-1320x2868": (440, 956), "6.5in-1284x2778": (428, 926)}
SHOTS = [("09-sign-in", "?ios=1#me"), ("01-home", "?ios=1"), ("02-rules", "?ios=1&screen=rules"), ("05-wall", "?ios=1#wall"), ("04-result", "?ios=1&screen=result"), ("08-sits-packs", "?ios=1#me")]
with sync_playwright() as p:
    b = p.chromium.launch()
    for label, (w, h) in SIZES.items():
        os.makedirs(f"{OUT}/{label}", exist_ok=True)
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=3, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 StishSitsApp/1.1.0")
        ctx.add_init_script(IOS_MOCK)
        import json as _j
        PK = {"enabled": True, "accountTag": "00000000-0000-4000-8000-000000000000", "packs": [
            {"productId": "sits_300", "sits": 300, "label": "300 SITS", "tag": ""},
            {"productId": "sits_600", "sits": 600, "label": "600 SITS", "tag": "Most popular"},
            {"productId": "sits_1500", "sits": 1500, "label": "1,500 SITS", "tag": "Best value"}]}
        ctx.route("**/index.php?r=%2Fapi%2Fapple%2Fpacks*", lambda r: r.fulfill(status=200, content_type="application/json", body=_j.dumps(PK)))
        pg = ctx.new_page()
        pg.goto("https://stishsits.com/app/?ios=1"); pg.wait_for_timeout(2500)
        for name, q in SHOTS:
            pg.goto("https://stishsits.com/app/" + q.replace("?ios=1", "?ios=1&n=" + name)); pg.wait_for_timeout(3500)
            if name == "08-sits-packs":
                pg.wait_for_selector("#packs .pack", timeout=15000); pg.evaluate("document.querySelector('#shopCard').scrollIntoView({block: 'center'})"); pg.wait_for_timeout(800)
            if name == "09-sign-in":
                pg.evaluate("document.querySelector('#acctCard').scrollIntoView({block: 'center'})"); pg.wait_for_timeout(600)
            pg.screenshot(path=f"{OUT}/{label}/{name}.png")
        ctx.close()
    b.close()
print("done")
