"""调试帖子详情页获取博主名称"""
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
        print(f"访问帖子: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(5)
        
        # 截图
        await page.screenshot(path="debug_author.png")
        
        # 查找博主链接和名称
        print("\n查找博主相关元素:")
        
        # 方法1: 查找所有指向用户主页的链接
        user_links = await page.query_selector_all("a[href*='/user/profile/']")
        print(f"\n找到 {len(user_links)} 个用户链接")
        for i, link in enumerate(user_links[:5]):
            href = await link.get_attribute("href")
            text = await link.text_content()
            cls = await link.get_attribute("class")
            print(f"  [{i}] href={href[:60] if href else ''}...")
            print(f"       text='{text.strip()[:50] if text else ''}'")
            print(f"       class={cls}")
        
        # 方法2: 查找包含用户信息的容器
        print("\n查找作者容器:")
        for sel in [".author-wrapper", "[class*='author']", ".user-name", "[class*='user']"]:
            elems = await page.query_selector_all(sel)
            if elems:
                print(f"  {sel}: {len(elems)} 个")
                for elem in elems[:2]:
                    text = await elem.text_content()
                    print(f"    text='{text.strip()[:80] if text else ''}'")
        
        # 方法3: 获取页面HTML片段
        html = await page.content()
        # 查找包含 user/profile 的部分
        import re
        matches = re.findall(r'<a[^>]*href="[^"]*/user/profile/[^"]*"[^>]*>(.*?)</a>', html[:50000])
        print(f"\n从HTML提取的用户链接内容:")
        for i, match in enumerate(matches[:5]):
            # 清理HTML标签
            clean = re.sub(r'<[^>]+>', '', match).strip()
            print(f"  [{i}] '{clean[:50]}'")
        
        await context.close()

asyncio.run(debug())
