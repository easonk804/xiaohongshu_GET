"""Result formatter for structuring output."""

from typing import Any


class ResultFormatter:
    """Formats execution results for user display."""

    @staticmethod
    def format(result: dict[str, Any], intent: str) -> str:
        """Format result based on intent type.

        Args:
            result: Execution result dict
            intent: Intent type

        Returns:
            Formatted string for display
        """
        if not result.get("success", False):
            return ResultFormatter._format_error(result)

        if intent == "browse_post":
            return ResultFormatter._format_post(result)
        elif intent == "browse_account":
            return ResultFormatter._format_account(result)
        elif intent == "search":
            return ResultFormatter._format_search(result)
        elif intent == "analyze_blogger":
            return ResultFormatter._format_blogger_analysis(result)
        else:
            return "未知结果格式"

    @staticmethod
    def _format_error(result: dict[str, Any]) -> str:
        """Format error message."""
        error = result.get("error", "未知错误")
        return f"❌ 执行失败: {error}"

    @staticmethod
    def _format_post(result: dict[str, Any]) -> str:
        """Format post details."""
        lines = []

        title = result.get("title", "未知标题")
        lines.append(f"📝 **帖子标题**: {title}")

        content = result.get("content")
        if content:
            # Truncate long content
            if len(content) > 500:
                content = content[:500] + "..."
            lines.append(f"📄 **正文内容**: {content}")

        likes = result.get("likes", 0)
        collects = result.get("collects", 0)
        comments = result.get("comments", 0)
        lines.append(f"❤️ 点赞: {likes} | ⭐ 收藏: {collects} | 💬 评论: {comments}")

        publish_time = result.get("publish_time")
        if publish_time:
            lines.append(f"📅 发布时间: {publish_time}")

        image_count = result.get("image_count", 0)
        lines.append(f"🖼️ 图片数量: {image_count}")

        author_name = result.get("author_name")
        if author_name:
            lines.append(f"👤 作者: {author_name}")

        source_url = result.get("source_url")
        if source_url:
            lines.append(f"🔗 来源: {source_url}")

        return "\n".join(lines)

    @staticmethod
    def _format_account(result: dict[str, Any]) -> str:
        """Format account profile."""
        lines = []

        nickname = result.get("nickname", "未知用户")
        lines.append(f"👤 **昵称**: {nickname}")

        description = result.get("description")
        if description:
            lines.append(f"📝 简介: {description}")

        fans_count = result.get("fans_count", 0)
        follow_count = result.get("follow_count", 0)
        liked_count = result.get("liked_count", 0)
        lines.append(f"👥 粉丝: {fans_count} | 关注: {follow_count} | 获赞: {liked_count}")

        notes = result.get("notes", [])
        if notes:
            lines.append("\n📚 **笔记列表**:")
            for i, note in enumerate(notes[:10], 1):
                title = note.get("title", "无标题")
                likes = note.get("likes", 0)
                lines.append(f"  {i}. {title} (❤️ {likes})")

        source_url = result.get("source_url")
        if source_url:
            lines.append(f"\n🔗 来源: {source_url}")

        return "\n".join(lines)

    @staticmethod
    def _format_search(result: dict[str, Any]) -> str:
        """Format search results."""
        lines = []

        keyword = result.get("keyword", "")
        lines.append(f"🔍 **搜索关键词**: {keyword}")

        results = result.get("results", [])
        if not results:
            lines.append("未找到相关内容，请尝试其他关键词")
        else:
            lines.append(f"\n找到 {len(results)} 条结果:\n")
            for i, item in enumerate(results, 1):
                title = item.get("title", "无标题")
                author = item.get("author", "未知作者")
                likes = item.get("likes", 0)
                link = item.get("link", "")

                lines.append(f"**{i}. {title}**")
                lines.append(f"   作者: {author} | ❤️ {likes}")
                if link:
                    lines.append(f"   🔗 {link}")
                lines.append("")

        source_url = result.get("source_url")
        if source_url:
            lines.append(f"🔗 搜索页面: {source_url}")

        return "\n".join(lines)

    @staticmethod
    def _format_blogger_analysis(result: dict[str, Any]) -> str:
        """Format blogger analysis results."""
        lines = []

        keyword = result.get("keyword", "")
        lines.append(f"📊 **[{keyword}] 领域优质博主分析**\n")

        bloggers = result.get("bloggers", [])
        if not bloggers:
            lines.append("未找到符合条件的优质博主，请尝试其他关键词")
        else:
            lines.append(f"筛选出 {len(bloggers)} 位高流量博主:\n")
            
            for i, blogger in enumerate(bloggers, 1):
                nickname = blogger.get("nickname", "未知博主")
                fans = blogger.get("fans_count", 0)
                avg_likes = blogger.get("avg_likes", 0)
                avg_collects = blogger.get("avg_collects", 0)
                avg_comments = blogger.get("avg_comments", 0)
                total_likes = blogger.get("total_likes", 0)
                total_collects = blogger.get("total_collects", 0)
                total_comments = blogger.get("total_comments", 0)
                post_count = blogger.get("post_count", 0)
                desc = blogger.get("description", "")
                profile_url = blogger.get("profile_url", "")
                posts = blogger.get("posts", [])

                lines.append(f"**{i}. {nickname}**")
                lines.append(f"   👥 粉丝: {fans:,}")
                lines.append(f"   📊 平均互动: ❤️ {avg_likes:,} | ⭐ {avg_collects:,} | 💬 {avg_comments:,}")
                lines.append(f"   📈 总互动: ❤️ {total_likes:,} | ⭐ {total_collects:,} | 💬 {total_comments:,} (共 {post_count} 篇帖子)")
                if desc:
                    desc_short = desc[:100] + "..." if len(desc) > 100 else desc
                    lines.append(f"   📝 简介: {desc_short}")
                if profile_url:
                    lines.append(f"   🔗 {profile_url}")
                
                if posts:
                    lines.append("   📌 热门帖子:")
                    for post in sorted(posts, key=lambda x: x["likes"], reverse=True)[:3]:
                        title = post.get("title", "无标题")[:30]
                        likes = post.get("likes", 0)
                        collects = post.get("collects", 0)
                        comments = post.get("comments", 0)
                        lines.append(f"      - {title}... (❤️ {likes:,} | ⭐ {collects:,} | 💬 {comments:,})")
                
                lines.append("")

        return "\n".join(lines)
