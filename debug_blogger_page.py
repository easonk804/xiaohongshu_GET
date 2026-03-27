"""调试博主主页"""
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
        
        # 访问博主主页
        url = "https://www.xiaohongshu.com/user/profile/65e29241000000000500a788"
        print(f"访问博主主页: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(5)
        
        # 截图
        await page.screenshot(path="debug_blogger.png", full_page=True)
        print("截图已保存: debug_blogger.png")
        
        # 测试选择器
        selectors = {
            "nickname": [
                ".user-name",
                "[class*='user-name']",
                ".user-info .name",
                "[class*='nickname']",
                "h1",
                "[class*='title']",
            ],
            "description": [
                ".user-desc",
                "[class*='user-desc']",
                ".user-info .desc",
                "[class*='desc']",
                "[class*='bio']",
            ],
            "fans": [
                ".fans .count",
                "[class*='fans'] .count",
                "[class*='fans']",
                "[data-count]",
            ],
        }
        
        for name, sel_list in selectors.items():
            print(f"\n{name}:")
            for sel in sel_list:
                elem = await page.query_selector(sel)
                if elem:
                    text = await elem.text_content()
                    print(f"  '{sel}': '{text.strip()[:100] if text else ''}'")
        
        # 查找所有包含"粉丝"的元素
        print("\n查找包含'粉丝'的元素:")
        all_text = await page.query_selector_all("*")
        for elem in all_text[:50]:
            try:
                text = await elem.text_content()
                if text and "粉丝" in text:
                    cls = await elem.get_attribute("class")
                    print(f"  class={cls}, text='{text.strip()[:50]}'")
            except:
                pass
        
        await context.close()

asyncio.run(debug())
