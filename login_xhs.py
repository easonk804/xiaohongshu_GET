"""登录小红书保存登录态"""
import asyncio
import os
from playwright.async_api import async_playwright

async def login():
    # 创建用户数据目录
    user_data_dir = os.path.expanduser("~/.xhs_agent/chrome_profile")
    os.makedirs(user_data_dir, exist_ok=True)
    
    print(f"使用 Chrome 用户数据目录: {user_data_dir}")
    print("将打开浏览器，请手动登录小红书...")
    print("登录完成后，关闭浏览器即可保存登录态\n")
    
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
            ],
        )
        
        # 使用已有页面或创建新页面
        if len(context.pages) > 0:
            page = context.pages[0]
        else:
            page = await context.new_page()
        
        # 访问小红书首页
        await page.goto("https://www.xiaohongshu.com")
        
        print("浏览器已打开，请在浏览器中登录小红书...")
        print("登录成功后，按 Ctrl+C 或关闭浏览器窗口结束")
        
        # 等待用户操作
        try:
            # 等待用户登录，检查登录状态
            while True:
                await asyncio.sleep(5)
                # 检查是否已登录（通过检查是否有用户头像等元素）
                try:
                    logged_in = await page.query_selector(".user-info, [class*='user-info'], .login-btn")
                    if logged_in:
                        print("检测到登录状态变化...")
                except:
                    pass
        except KeyboardInterrupt:
            print("\n正在关闭浏览器...")
        
        await context.close()
        print("登录态已保存，可以运行测试了")

if __name__ == "__main__":
    asyncio.run(login())
