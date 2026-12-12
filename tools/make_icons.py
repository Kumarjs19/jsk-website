"""Builds the logo, favicons and share image from the real brand logo in tools/brand/jsk-logo.png.
Run from the repo root:  python3 tools/make_icons.py     (needs Pillow, numpy and Playwright)"""
import asyncio, os
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "tools/brand/jsk-logo.png")
IMG = os.path.join(ROOT, "assets/img"); os.makedirs(IMG, exist_ok=True)

im = Image.open(SRC).convert("RGBA")
a = np.array(im); rgb = a[..., :3].astype(int)
mask = (a[..., 3] > 20) & ~((rgb > 240).all(axis=2))
ys, xs = np.where(mask)
x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
pad = 12
logo = im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
H = 132; W = round(logo.width * H / logo.height)
logo.resize((W, H), Image.LANCZOS).save(os.path.join(IMG, "logo.png"), optimize=True)
print("logo", W, H)

# Square mark (wafer leaf + J) for favicons
mark = im.crop((x0 - pad, y0 - pad, x0 + 245, y0 + 330))
side = max(mark.size) + 40
def square(size, bg=(255, 255, 255, 255), radius=False):
    canvas = Image.new("RGBA", (side, side), bg)
    canvas.alpha_composite(mark, ((side - mark.width) // 2, (side - mark.height) // 2))
    return canvas.resize((size, size), Image.LANCZOS)
square(512).save(os.path.join(IMG, "icon-512.png"), optimize=True)
square(180).save(os.path.join(ROOT, "apple-touch-icon.png"), optimize=True)
square(192).save(os.path.join(ROOT, "favicon-192.png"), optimize=True)
square(48).convert("RGBA").save(os.path.join(ROOT, "favicon.ico"), sizes=[(48, 48), (32, 32), (16, 16)])

# Share image 1200x630: real logo on white
from playwright.async_api import async_playwright
FONT = os.path.join(ROOT, "assets/fonts/inter-latin-wght-normal.woff2")
LOGO = os.path.join(IMG, "logo.png")
HTML = f"""<html><head><style>
@font-face {{ font-family: Inter; src: url('file://{FONT}'); font-weight: 100 900; }}
body {{ margin:0; width:1200px; height:630px; background:#fff; font-family: Inter, sans-serif; color:#0f1720; position:relative; overflow:hidden; }}
.bar {{ position:absolute; left:0; top:0; bottom:0; width:18px; background:#ea580c; }}
img {{ position:absolute; left:90px; top:70px; height:190px; }}
h1 {{ position:absolute; left:90px; top:300px; margin:0; width:1000px; font-size:70px; line-height:1.08; letter-spacing:-0.03em; font-weight:800; }}
h1 span {{ color:#c2410c; }}
p {{ position:absolute; left:90px; bottom:54px; margin:0; font-size:28px; color:#4a5663; }}
</style></head><body><div class="bar"></div><img src="file://{LOGO}">
<h1>Precision diamond tooling. <span>PCD regrinding and retipping, Bengaluru.</span></h1>
<p>Silicon wafer slicing in development &middot; jskt.in</p></body></html>"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1200, "height": 630})
        await pg.set_content(HTML); await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(IMG, "og-image.png")); await b.close()
asyncio.run(main())
print("done")
