"""重新生成 docs/screenshots 下的截图（需 playwright 与本地服务）。

用法：
    python -m app.wsgi            # 另开一个终端
    python scripts/shoot.py       # 默认连 http://127.0.0.1:8000
"""
import asyncio
import os
import sys
from pathlib import Path

BASE = os.environ.get("SHOOT_BASE", "http://127.0.0.1:8000")
OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"


async def main():
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
        await pg.goto(BASE + "/login")
        await pg.screenshot(path=str(OUT / "01-login.png"))
        await pg.fill("input[name=username]", os.environ.get("APP_DEMO_USER", "demo"))
        await pg.fill("input[name=password]", os.environ.get("APP_DEMO_PASSWORD", "demo1234"))
        await pg.click("button[type=submit]")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=str(OUT / "02-home.png"))
        await pg.click("a.open >> nth=0")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=str(OUT / "05-downstream.png"))
        await pg.goto(BASE + "/stats")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=str(OUT / "03-stats.png"))
        await pg.goto(BASE + "/no-such-page")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=str(OUT / "04-error.png"))
        await b.close()
    print("截图已更新 →", OUT)


if __name__ == "__main__":
    asyncio.run(main())
