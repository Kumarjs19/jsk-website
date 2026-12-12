"""Render PNG icons and the social share image with Playwright (run once; outputs are committed in public/)."""
import asyncio, os, sys
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUB = os.path.join(ROOT, "public")
FONT = os.path.join(PUB, "assets/fonts/inter-latin-wght-normal.woff2")
fav = open(os.path.join(PUB, "favicon.svg")).read()
logo = open(os.path.join(PUB, "assets/img/logo-on-dark.svg")).read()

OG = f"""<html><head><style>
@font-face {{ font-family: Inter; src: url('file://{FONT}'); font-weight: 100 900; }}
body {{ margin:0; width:1200px; height:630px; background:#0b1220; font-family: Inter, sans-serif; color:#fff; position:relative; overflow:hidden; }}
.glow {{ position:absolute; right:-160px; top:-200px; width:760px; height:760px; border-radius:50%; background:radial-gradient(circle, rgba(234,88,12,.45), transparent 65%); }}
.logo {{ position:absolute; left:72px; top:64px; }} .logo svg {{ height:84px; width:auto; }}
h1 {{ position:absolute; left:72px; top:230px; margin:0; width:900px; font-size:76px; line-height:1.05; letter-spacing:-0.03em; font-weight:800; }}
h1 span {{ color:#fdba74; }}
p {{ position:absolute; left:72px; bottom:64px; margin:0; font-size:30px; color:rgba(255,255,255,.78); }}
</style></head><body><div class="glow"></div>
<div class="logo">{logo}</div>
<h1>Precision diamond tooling. <span>Regrinding and retipping in Bengaluru.</span></h1>
<p>PCD tools &middot; Silicon wafer slicing in development &middot; jskt.in</p>
</body></html>"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for size, name in [(512, "assets/img/icon-512.png"), (180, "apple-touch-icon.png"), (48, "favicon-48.png")]:
            pg = await b.new_page(viewport={"width": size, "height": size})
            await pg.set_content(f"<body style='margin:0'>{fav.replace('<svg ', f'<svg width=\"{size}\" height=\"{size}\" ')}</body>")
            await pg.screenshot(path=os.path.join(PUB, name), omit_background=True)
            await pg.close()
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        await pg.set_content(OG); await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(PUB, "assets/img/og-image.png"))
        await b.close()
asyncio.run(main())
from PIL import Image
im = Image.open(os.path.join(PUB, "favicon-48.png")).convert("RGBA")
im.save(os.path.join(PUB, "favicon.ico"), sizes=[(48, 48), (32, 32), (16, 16)])
os.remove(os.path.join(PUB, "favicon-48.png"))
print("icons ok")
