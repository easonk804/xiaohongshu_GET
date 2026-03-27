import asyncio
from src.browser.search_browser import SearchBrowser

async def test():
    browser = SearchBrowser()
    try:
        result = await browser.execute('教学物理的博主')
        print('Success:', result.get('success'))
        print('Error:', result.get('error'))
        print('Results count:', len(result.get('results', [])))
        if result.get('results'):
            for r in result['results'][:5]:
                print(' -', r.get('title'), '|', r.get('author'), '|', r.get('likes'))
    except Exception as e:
        print('Exception:', e)
        import traceback
        traceback.print_exc()
    finally:
        await browser.close()

asyncio.run(test())
