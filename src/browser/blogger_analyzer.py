"""博主分析器：搜索博主、筛选流量好的博主、分析原因"""

import asyncio
import logging
import re
from typing import Any, Optional
from urllib.parse import quote

from .base_browser import BaseBrowser

logger = logging.getLogger(__name__)


class BloggerAnalyzer(BaseBrowser):
    """博主分析器：搜索、筛选、分析
    
    工作流程：
    1. 搜索关键词，收集帖子列表
    2. 筛选高赞帖子，访问详情获取收藏和评论数
    3. 综合点赞、收藏、评论判断博主质量
    4. 记录符合条件的优质博主
    """

    SELECTORS = {
        # 搜索结果页 - 使用 note-item 获取帖子容器
        "search_result_container": ".note-item, [class*='note-item']",
        "search_result_link": "a[href*='/explore/'], a[href*='/discovery/item/']",
        "post_title": ".title, [class*='title'], span, div",
        "post_likes": ".like .count, [class*='like'] .count, [class*='count'], span",
        "author_name": ".author, [class*='author'], .user-name, [class*='name']",
        "author_link": "a",
        # 帖子详情页
        "post_content": ".note-content .desc, .note-item .desc, [class*='desc']",
        "post_collects": ".collect-wrapper .count, [class*='collect'] .count, [class*='collect'] span",
        "post_comments": ".chat-wrapper .count, [class*='chat'] .count, .interact-container .comment-count, [class*='comment'] span",
        "post_author_name": ".author-wrapper .username, [class*='author'] .username, .user-name, [class*='nickname']",
        "post_author_link": ".author-wrapper a, [class*='author'] a, a[href*='/user/profile/']",
        # 博主主页
        "blogger_nickname": ".user-name, [class*='user-name'], .user-info .name",
        "blogger_desc": ".user-desc, [class*='user-desc'], .user-info .desc",
        "blogger_fans": ".fans .count, [class*='fans'] .count",
        "blogger_notes": ".note-item, [class*='note-item'], .feeds-item",
        "note_likes": ".like .count, [class*='like'] .count",
    }

    SEARCH_URL = "https://www.xiaohongshu.com/search_result?keyword={keyword}"

    async def execute(
        self, 
        keyword: str, 
        top_n: int = 5,
        min_likes: int = 500,
        min_collects: int = 100,
        min_comments: int = 50,
        max_posts_to_check: int = 20,
    ) -> dict[str, Any]:
        """
        分析某关键词下的优质博主
        
        Args:
            keyword: 搜索关键词
            top_n: 返回前N个优质博主
            min_likes: 最低点赞数筛选阈值
            min_collects: 最低收藏数筛选阈值
            min_comments: 最低评论数筛选阈值
            max_posts_to_check: 最多检查多少个帖子详情
            
        Returns:
            包含博主列表和流量分析的结果
        """
        result = {
            "keyword": keyword,
            "bloggers": [],
            "success": False,
            "error": None,
        }

        try:
            # 1. 搜索关键词
            search_url = self.SEARCH_URL.format(keyword=quote(keyword))
            await self.navigate(search_url)
            await asyncio.sleep(3)

            # 2. 收集搜索结果中的帖子
            page = await self._ensure_browser()
            
            # 先获取帖子链接
            link_items = await page.query_selector_all(self.SELECTORS["search_result_link"])
            logger.info(f"找到 {len(link_items)} 个帖子链接")
            
            # 收集帖子信息
            posts_data = []
            seen_links = set()
            
            for link_elem in link_items[:max_posts_to_check * 2]:
                try:
                    href = await link_elem.get_attribute("href")
                    if not href or href in seen_links:
                        continue
                    seen_links.add(href)
                    
                    # 构建完整链接
                    if href.startswith("/"):
                        href = f"https://www.xiaohongshu.com{href}"
                    
                    # 只保留帖子链接
                    if "/explore/" not in href and "/discovery/item/" not in href:
                        continue
                    
                    # 从父元素或链接元素获取文本
                    parent = await link_elem.evaluate_handle("el => el.closest('.note-item') || el.closest('[class*=\\'note-item\\']') || el.parentElement")
                    if parent:
                        try:
                            item_text = await parent.evaluate("el => el.textContent")
                        except:
                            item_text = await link_elem.text_content() or ""
                    else:
                        item_text = await link_elem.text_content() or ""
                    
                    # 解析帖子信息
                    post_info = self._parse_search_result_text(item_text)
                    
                    posts_data.append({
                        "title": post_info["title"],
                        "link": href,
                        "likes": post_info["likes"],
                        "author": post_info["author"],
                    })
                    
                except Exception as e:
                    logger.debug(f"解析帖子失败: {e}")
                    continue

            # 3. 按点赞数排序，筛选高赞帖子
            posts_data.sort(key=lambda x: x["likes"], reverse=True)
            top_posts = posts_data[:max_posts_to_check]
            
            logger.info(f"搜索到 {len(posts_data)} 个帖子，将检查前 {len(top_posts)} 个高赞帖子")

            # 4. 访问高赞帖子详情，获取收藏和评论数
            blogger_data = {}  # {博主链接: {posts: [], total_likes, total_collects, total_comments}}
            
            for i, post in enumerate(top_posts):
                try:
                    logger.info(f"检查帖子 {i+1}/{len(top_posts)}: {post['title'][:30]}... (点赞: {post['likes']})")
                    
                    # 访问帖子详情
                    post_detail = await self._get_post_detail(post["link"])
                    
                    # 合并搜索时的点赞数（更准确）
                    post_detail["likes"] = post["likes"]
                    post["collects"] = post_detail.get("collects", 0)
                    post["comments"] = post_detail.get("comments", 0)
                    
                    # 获取博主链接
                    author_link = post_detail.get("author_link")
                    if not author_link:
                        logger.warning(f"帖子无博主链接: {post['link']}")
                        continue
                    
                    # 构建完整博主链接
                    if author_link.startswith("/"):
                        author_link = f"https://www.xiaohongshu.com{author_link}"
                    
                    # 提取博主ID
                    blogger_id = self._extract_blogger_id(author_link)
                    if not blogger_id:
                        blogger_id = author_link  # 使用完整链接作为ID
                    
                    # 累计博主数据
                    if blogger_id not in blogger_data:
                        blogger_data[blogger_id] = {
                            "profile_url": author_link,
                            "nickname": post_detail.get("author_name"),  # 保存博主名称
                            "posts": [],
                            "total_likes": 0,
                            "total_collects": 0,
                            "total_comments": 0,
                        }
                    
                    blogger_data[blogger_id]["posts"].append({
                        "title": post["title"],
                        "link": post["link"],
                        "likes": post["likes"],
                        "collects": post["collects"],
                        "comments": post["comments"],
                        "author_name": post_detail.get("author_name"),  # 保存博主名称
                    })
                    blogger_data[blogger_id]["total_likes"] += post["likes"]
                    blogger_data[blogger_id]["total_collects"] += post["collects"]
                    blogger_data[blogger_id]["total_comments"] += post["comments"]
                    
                    # 延迟避免被检测
                    await self._random_delay()
                    
                except Exception as e:
                    logger.warning(f"检查帖子失败: {e}")
                    continue

            # 5. 筛选符合条件的博主（综合点赞、收藏、评论）
            qualified_bloggers = []
            
            for blogger_id, data in blogger_data.items():
                # 计算平均互动数据
                post_count = len(data["posts"])
                avg_likes = data["total_likes"] / post_count if post_count > 0 else 0
                avg_collects = data["total_collects"] / post_count if post_count > 0 else 0
                avg_comments = data["total_comments"] / post_count if post_count > 0 else 0
                
                # 筛选条件：至少有一篇帖子达到标准
                has_qualified_post = any(
                    p["likes"] >= min_likes and p["collects"] >= min_collects and p["comments"] >= min_comments
                    for p in data["posts"]
                )
                
                # 或者平均数据达到标准
                avg_qualified = avg_likes >= min_likes and avg_collects >= min_collects and avg_comments >= min_comments
                
                if has_qualified_post or avg_qualified:
                    qualified_bloggers.append({
                        "blogger_id": blogger_id,
                        "profile_url": data["profile_url"],
                        "total_likes": data["total_likes"],
                        "total_collects": data["total_collects"],
                        "total_comments": data["total_comments"],
                        "avg_likes": int(avg_likes),
                        "avg_collects": int(avg_collects),
                        "avg_comments": int(avg_comments),
                        "post_count": post_count,
                        "posts": data["posts"],
                    })

            # 6. 按综合评分排序（点赞*1 + 收藏*2 + 评论*3）
            qualified_bloggers.sort(
                key=lambda x: x["total_likes"] + x["total_collects"] * 2 + x["total_comments"] * 3,
                reverse=True
            )
            qualified_bloggers = qualified_bloggers[:top_n]

            # 7. 获取博主详细信息（补充主页信息）
            for blogger in qualified_bloggers:
                # 先保存已有的名称（从帖子详情获取）
                existing_name = blogger.get("nickname")
                
                try:
                    blogger_info = await self._get_blogger_info(blogger["profile_url"])
                    # 只补充缺失的信息，不覆盖已有名称
                    if blogger_info.get("nickname") and not existing_name:
                        blogger["nickname"] = blogger_info["nickname"]
                    if blogger_info.get("fans_count", 0) > 0:
                        blogger["fans_count"] = blogger_info["fans_count"]
                    if blogger_info.get("description"):
                        blogger["description"] = blogger_info["description"]
                except Exception as e:
                    logger.debug(f"获取博主主页信息失败: {e}")
                
                # 确保有昵称（使用帖子详情获取的名称）
                if not blogger.get("nickname"):
                    # 从帖子中获取第一个博主的名称
                    for post in blogger.get("posts", []):
                        if post.get("author_name"):
                            blogger["nickname"] = post["author_name"]
                            break
                
                result["bloggers"].append(blogger)

            result["success"] = True

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"博主分析失败: {e}")

        return result

    async def _get_post_detail(self, url: str) -> dict[str, Any]:
        """获取帖子详情（收藏、评论、博主链接）
        
        注意：小红书帖子详情页是弹窗形式，互动数据可能动态渲染
        当前主要获取博主链接，收藏评论暂时从搜索结果估算
        """
        detail = {
            "collects": 0,
            "comments": 0,
            "author_name": None,
            "author_link": None,
        }

        try:
            await self.navigate(url)
            await asyncio.sleep(2)
            
            page = await self._ensure_browser()
            
            # 获取博主链接和名称 - 使用 a.author 选择器
            # 注意：第一个链接可能是"我"（当前用户），需要排除
            author_links = await page.query_selector_all("a.author, a[href*='/user/profile/']")
            
            for link in author_links:
                try:
                    href = await link.get_attribute("href")
                    text = await link.text_content()
                    
                    # 排除"我"（当前用户）和无效链接
                    if not href or not text:
                        continue
                    if text.strip() == "我":
                        continue
                    if "/user/profile/" not in href:
                        continue
                    
                    # 清理链接
                    clean_href = href.split("?")[0]
                    if clean_href.startswith("/"):
                        clean_href = f"https://www.xiaohongshu.com{clean_href}"
                    
                    detail["author_link"] = clean_href
                    detail["author_name"] = text.strip()
                    break
                except:
                    continue

            # 尝试获取收藏和评论数
            try:
                count_elems = await page.query_selector_all(".count, [class*='count']")
                counts = []
                for elem in count_elems[:5]:
                    text = await elem.text_content()
                    if text:
                        num = self._parse_count(text)
                        if num > 0:
                            counts.append(num)
                
                if len(counts) >= 3:
                    detail["collects"] = counts[1] if len(counts) > 1 else 0
                    detail["comments"] = counts[2] if len(counts) > 2 else 0
            except:
                pass

            logger.info(f"帖子详情: 收藏={detail['collects']}, 评论={detail['comments']}, 博主={detail['author_name']}")

        except Exception as e:
            logger.warning(f"获取帖子详情失败: {e}")

        return detail

    async def _get_blogger_info(self, url: str) -> dict[str, Any]:
        """获取博主详细信息
        
        注意：博主主页可能需要扫码验证，所以主页信息是可选的
        主要信息从帖子详情页获取
        """
        info = {
            "nickname": None,
            "description": None,
            "fans_count": 0,
        }

        try:
            await self.navigate(url)
            await asyncio.sleep(2)
            
            page = await self._ensure_browser()
            
            # 检查是否需要扫码验证
            page_text = await page.content()
            if "扫码验证" in page_text or "保护账号安全" in page_text:
                logger.info(f"博主主页需要扫码验证，跳过: {url}")
                return info
            
            # 获取昵称 - 尝试多种选择器
            for sel in [".user-name", "[class*='user-name']", ".user-info .name", "[class*='nickname']"]:
                nickname = await self.extract_text(sel)
                if nickname and len(nickname.strip()) > 0:
                    info["nickname"] = nickname.strip()
                    break

            # 获取简介
            for sel in [".user-desc", "[class*='user-desc']", ".user-info .desc", "[class*='bio']"]:
                desc = await self.extract_text(sel)
                if desc and len(desc.strip()) > 0 and "扫码" not in desc:
                    info["description"] = desc.strip()
                    break

            # 获取粉丝数
            for sel in [".fans .count", "[class*='fans'] .count", "[data-fans]"]:
                fans_text = await self.extract_text(sel)
                if fans_text:
                    info["fans_count"] = self._parse_count(fans_text)
                    if info["fans_count"] > 0:
                        break
            
            logger.info(f"博主主页信息: 昵称={info['nickname']}, 粉丝={info['fans_count']}")

        except Exception as e:
            logger.debug(f"获取博主主页信息失败: {e}")

        return info

    def _extract_blogger_id(self, url: str) -> Optional[str]:
        """从URL提取博主ID"""
        # 帖子链接格式: /explore/xxx 或 /discovery/item/xxx
        # 用户链接格式: /user/profile/xxx
        match = re.search(r'/user/profile/([a-zA-Z0-9]+)', url)
        if match:
            return match.group(1)
        
        # 从帖子链接中无法直接获取博主ID，返回None
        # 实际需要访问帖子页面获取作者信息
        return None

    def _parse_count(self, text: Optional[str]) -> int:
        """解析数字（支持万、千单位）"""
        if not text:
            return 0

        text = text.strip().lower()

        if "万" in text or "w" in text:
            num = re.search(r"[\d.]+", text)
            if num:
                return int(float(num.group()) * 10000)
        elif "千" in text or "k" in text:
            num = re.search(r"[\d.]+", text)
            if num:
                return int(float(num.group()) * 1000)

        num = re.search(r"\d+", text)
        return int(num.group()) if num else 0

    def _extract_likes_from_text(self, text: Optional[str]) -> int:
        """从文本中提取点赞数（用于搜索结果页）"""
        if not text:
            return 0
        
        # 尝试匹配常见的点赞格式
        # 例如: "1.2万" "500" "12"
        patterns = [
            r'(\d+\.?\d*)\s*[万w]',  # 匹配 "1.2万"
            r'(\d+)',  # 匹配纯数字
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                num = float(match.group(1))
                if '万' in text.lower() or 'w' in text.lower():
                    return int(num * 10000)
                elif '千' in text.lower() or 'k' in text.lower():
                    return int(num * 1000)
                return int(num)
        
        return 0

    def _parse_search_result_text(self, text: str) -> dict:
        """解析搜索结果文本，提取标题、作者、点赞数
        
        文本格式示例: "国外的几个学物理网站科学奇妙库01-2225"
        结构: 标题 + 作者 + 日期(MM-DD) + 点赞数
        """
        result = {
            "title": "",
            "author": "",
            "likes": 0,
        }
        
        if not text:
            return result
        
        # 清理文本
        text = ' '.join(text.split())
        
        # 尝试匹配日期格式 (MM-DD 或 YYYY-MM-DD)
        date_match = re.search(r'(\d{1,2}-\d{1,2}|\d{4}-\d{1,2}-\d{1,2})', text)
        
        if date_match:
            date_pos = date_match.start()
            # 日期之前是标题+作者，日期之后是点赞数
            before_date = text[:date_pos].strip()
            after_date = text[date_match.end():].strip()
            
            # 从after_date提取点赞数（最后一个数字）
            likes_match = re.search(r'(\d+\.?\d*)\s*[万千wWkK]?', after_date)
            if likes_match:
                likes_str = after_date[likes_match.start():]
                result["likes"] = self._parse_count(likes_str)
            
            # 从before_date分离标题和作者
            # 作者通常是较短的中文字符串，在末尾
            # 尝试找到作者名（通常是2-10个中文字符）
            author_match = re.search(r'([一-龥a-zA-Z0-9]{2,15})$', before_date)
            if author_match:
                result["author"] = author_match.group(1)
                result["title"] = before_date[:author_match.start()].strip()
            else:
                result["title"] = before_date
        else:
            # 没有日期，尝试从末尾提取点赞数
            likes_match = re.search(r'(\d+\.?\d*)\s*[万千wWkK]?$', text)
            if likes_match:
                result["likes"] = self._parse_count(text[likes_match.start():])
                text = text[:likes_match.start()].strip()
            
            result["title"] = text
        
        return result
