"""调试已登录状态的搜索页面"""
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
        
        # 访问搜索页面
        url = "https://www.xiaohongshu.com/search_result?keyword=%E7%89%A9%E7%90%86%E6%95%99%E5%AD%A6"
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(5)
        
        # 截图
        await page.screenshot(path="debug_logged_in.png", full_page=True)
        print("截图已保存: debug_logged_in.png")
        
        # 查找帖子元素
        selectors_to_try = [
            "a[href*='/explore/']",
            "a[href*='/discovery/item/']",
            "section a",
            ".feeds-page a",
            "[class*='feeds'] a",
            ".note-item",
            "[class*='note-item']",
        ]
        
        for sel in selectors_to_try:
            items = await page.query_selector_all(sel)
            print(f"\n选择器 '{sel}': {len(items)} 个")
            
            if items:
                for i, item in enumerate(items[:3]):
                    href = await item.get_attribute("href")
                    text = await item.text_content()
                    text_clean = ' '.join(text.split())[:100] if text else ""
                    print(f"  [{i}] href={href}")
                    print(f"      text={text_clean}")
        
        await context.close()

asyncio.run(debug())
