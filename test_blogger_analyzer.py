"""测试博主分析器"""
import asyncio
import logging
from src.browser.blogger_analyzer import BloggerAnalyzer

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test():
    browser = BloggerAnalyzer()
    try:
        # 测试分析博主功能 - 降低筛选标准
        result = await browser.execute(
            keyword='物理教学',
            top_n=3,
            min_likes=0,  # 降低到0
            min_collects=0,
            min_comments=0,
            max_posts_to_check=3,  # 减少检查数量
        )
        
        print('\n' + '='*60)
        print('测试结果')
        print('='*60)
        print(f'成功: {result.get("success")}')
        print(f'错误: {result.get("error")}')
        print(f'关键词: {result.get("keyword")}')
        print(f'找到博主数: {len(result.get("bloggers", []))}')
        
        for i, blogger in enumerate(result.get("bloggers", []), 1):
            print(f'\n--- 博主 {i} ---')
            print(f'昵称: {blogger.get("nickname")}')
            print(f'粉丝: {blogger.get("fans_count", 0):,}')
            avg_likes = blogger.get("avg_likes", 0) or 0
            avg_collects = blogger.get("avg_collects", 0) or 0
            avg_comments = blogger.get("avg_comments", 0) or 0
            print(f'平均互动: ❤️ {avg_likes:,} | ⭐ {avg_collects:,} | 💬 {avg_comments:,}')
            total_likes = blogger.get("total_likes", 0) or 0
            total_collects = blogger.get("total_collects", 0) or 0
            total_comments = blogger.get("total_comments", 0) or 0
            print(f'总互动: ❤️ {total_likes:,} | ⭐ {total_collects:,} | 💬 {total_comments:,}')
            print(f'帖子数: {blogger.get("post_count")}')
            print(f'链接: {blogger.get("profile_url")}')
            
            posts = blogger.get("posts", [])
            if posts:
                print('帖子详情:')
                for p in posts[:2]:
                    print(f'  - {p.get("title", "")[:30]}...')
                    print(f'    ❤️ {p.get("likes"):,} | ⭐ {p.get("collects"):,} | 💬 {p.get("comments"):,}')
        
    except Exception as e:
        print(f'异常: {e}')
        import traceback
        traceback.print_exc()
    finally:
        await browser.close()

if __name__ == '__main__':
    asyncio.run(test())
