"""调试帖子弹窗内的互动数据"""
import asyncio
import os
from playwright.async_api import async_playwright

async def debug():
    user_data_dir = os.path.expanduser("~/.xhs_agent/chrome_profile")
    
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        
        page = context.pages[0] if context.pages else await context.new_page()
        
        # 访问帖子
        url = "https://www.xiaohongshu.com/explore/6971c7f7000000000a03d72d"
        print(f"访问: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(5)
        
        # 查找弹窗容器
        modal_selectors = [
            ".note-container",
            "[class*='note-container']",
            ".feeds-container",
            "[class*='modal']",
            "[class*='popup']",
        ]
        
        for sel in modal_selectors:
            elem = await page.query_selector(sel)
            if elem:
                print(f"\n找到弹窗容器: {sel}")
                html = await elem.inner_html()
                # 保存弹窗HTML
                filename = sel.replace('[', '').replace(']', '').replace('*', '').replace("'", '').replace(' ', '_')
                with open(f"debug_modal_{filename}.html", "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"  HTML已保存")
        
        # 查找所有包含数字的span
        print("\n查找所有包含数字的span:")
        spans = await page.query_selector_all("span")
        for i, span in enumerate(spans[:30]):
            text = await span.text_content()
            if text and any(c.isdigit() for c in text):
                cls = await span.get_attribute("class")
                parent = await span.evaluate("el => el.parentElement?.className || 'unknown'")
                print(f"  [{i}] class={cls}, parent={parent}, text='{text.strip()[:50]}'")
        
        # 查找互动区域
        print("\n查找互动区域:")
        interact_selectors = [
            ".like-wrapper",
            ".collect-wrapper", 
            ".comment-wrapper",
            "[class*='like']",
            "[class*='collect']",
            "[class*='comment']",
            "[class*='engagement']",
            "[class*='interact']",
        ]
        
        for sel in interact_selectors:
            items = await page.query_selector_all(sel)
            if items:
                print(f"\n{sel}: {len(items)} 个")
                for item in items[:3]:
                    text = await item.text_content()
                    print(f"  text: '{text.strip()[:100]}'")
        
        await context.close()

asyncio.run(debug())
