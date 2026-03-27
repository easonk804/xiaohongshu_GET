"""调试帖子详情页"""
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
        
        # 访问一个帖子详情页
        url = "https://www.xiaohongshu.com/explore/6971c7f7000000000a03d72d"
        print(f"访问帖子: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(5)
        
        # 截图
        await page.screenshot(path="debug_post_detail.png", full_page=True)
        print("截图已保存: debug_post_detail.png")
        
        # 查找各种元素
        selectors = {
            "likes": [".like-wrapper .count", "[class*='like'] .count", ".like-wrapper span"],
            "collects": [".collect-wrapper .count", "[class*='collect'] .count", ".collect-wrapper span"],
            "comments": [".chat-wrapper .count", "[class*='chat'] .count", ".comment-wrapper .count"],
            "author_name": [".author-wrapper .username", ".user-name", "[class*='author'] span"],
            "author_link": [".author-wrapper a", "a[href*='/user/profile/']"],
        }
        
        for name, sel_list in selectors.items():
            print(f"\n{name}:")
            for sel in sel_list:
                elem = await page.query_selector(sel)
                if elem:
                    text = await elem.text_content()
                    href = await elem.get_attribute("href") if name == "author_link" else None
                    print(f"  '{sel}': text='{text}', href={href}")
        
        # 获取页面HTML
        html = await page.content()
        with open("debug_post_detail.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("\nHTML已保存: debug_post_detail.html")
        
        await context.close()

asyncio.run(debug())
