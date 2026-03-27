"""调试搜索页面结构"""
import asyncio
from playwright.async_api import async_playwright

async def debug():
    async with async_playwright() as p:
        # 使用持久化上下文
        browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = await context.new_page()
        page.set_default_timeout(60000)
        
        # 访问搜索页面
        url = "https://www.xiaohongshu.com/search_result?keyword=%E7%89%A9%E7%90%86%E6%95%99%E5%AD%A6"
        print(f"访问: {url}")
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"页面加载警告: {e}")
        
        print("等待页面渲染...")
        await asyncio.sleep(8)
        
        # 截图
        await page.screenshot(path="debug_search.png")
        print("已保存截图: debug_search.png")
        
        # 检查页面标题
        title = await page.title()
        print(f"页面标题: {title}")
        
        # 尝试多种选择器
        selectors = [
            "section a",
            "[class*='feeds'] a",
            ".note-item",
            "[class*='note-item']",
            "a[href*='/explore/']",
            "a[href*='/discovery/item/']",
            "#search-results a",
            ".search-result a",
        ]
        
        for sel in selectors:
            items = await page.query_selector_all(sel)
            print(f"选择器 '{sel}': 找到 {len(items)} 个元素")
            if items and len(items) > 0:
                # 打印第一个元素的HTML
                html = await items[0].inner_html()
                print(f"  第一个元素HTML片段: {html[:200]}...")
                print()
        
        # 获取页面完整HTML
        html = await page.content()
        with open("debug_search.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("已保存页面HTML: debug_search.html")
        
        await browser.close()

asyncio.run(debug())
