import logging
import requests
import json
from typing import List, Dict, Any
from database import Database

print("SUMMARIZER V2 LOADED - Using DeepSeek API")

logger = logging.getLogger(__name__)


class Summarizer:
    """摘要生成模块 - 支持DeepSeek云端API调用"""

    def __init__(self, config: Dict[str, Any], database: Database):
        self.config = config
        self.database = database

        self.deepseek_config = config.get("deepseek", {})
        self.api_key = self.deepseek_config.get("api_key", "")
        self.model = self.deepseek_config.get("model", "deepseek-chat")
        self.api_url = self.deepseek_config.get("api_url", "https://api.deepseek.com/v1/chat/completions")
        self.timeout = self.deepseek_config.get("timeout", 60)
        
        self.use_deepseek = bool(self.api_key)
        logger.info(f"DeepSeek API enabled: {self.use_deepseek}")

    def _simple_summary(self, title: str, content: str, is_breaking: bool = False) -> str:
        """
        简单摘要（fallback）
        """
        max_len = 100 if is_breaking else 40

        text = title + " " + content[:200]
        text = text.replace("\n", " ").replace("\r", " ")

        if len(text) > max_len:
            text = text[:max_len]

            last_period = text.rfind("。")
            last_comma = text.rfind("，")

            if last_period > max_len * 0.6:
                text = text[:last_period + 1]
            elif last_comma > max_len * 0.6:
                text = text[:last_comma + 1]

        return text.strip()

    def _call_deepseek(self, prompt: str, max_tokens: int = 150) -> str:
        """
        调用DeepSeek API
        """
        if not self.use_deepseek:
            return ""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": max_tokens
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                data=json.dumps(data),
                timeout=self.timeout
            )

            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"].strip()
            else:
                logger.error(f"DeepSeek API error: {response.status_code} - {response.text}")
                return ""

        except Exception as e:
            logger.error(f"Failed to call DeepSeek API: {e}")
            return ""

    def generate_summary(self, title: str, content: str, is_breaking: bool = False) -> str:
        """
        生成摘要
        """
        if not self.use_deepseek:
            return self._simple_summary(title, content, is_breaking)

        if is_breaking:
            prompt = f"""请为以下新闻生成摘要，要求：

1. 格式：【一句话结论】直接说明发生了什么。【为什么重要】说明影响。
2. 长度：60-100字
3. 禁止重复标题原句
4. 禁止复述文章前两段
5. 必须提炼新的信息点
6. 不要废话，不要背景介绍
7. 直接输出正文，不要前缀

新闻标题：
{title}

新闻内容：
{content[:2000]}
"""
        else:
            prompt = f"""请为以下新闻生成摘要，要求：

你是专业新闻编辑。

要求：
1. 提炼核心事实、原因、影响
2. 禁止重复标题原句
3. 禁止复述文章前两段
4. 输出必须包含新的信息点
5. 信息密度高
6. 控制在40字以内
7. 不要套话，不要总结性空话

新闻标题：
{title}

新闻内容：
{content[:1000]}
"""

        summary = self._call_deepseek(prompt, max_tokens=150)
        
        if not summary:
            return self._simple_summary(title, content, is_breaking)

        summary = summary.replace("【一句话结论】", "")
        summary = summary.replace("【为什么重要】", "")
        summary = summary.replace("一句话结论：", "")
        summary = summary.replace("为什么重要：", "")

        return summary.strip()

    def generate_impact_analysis(self, title: str, content: str) -> str:
        """
        生成影响分析（用于头条）
        """
        if not self.use_deepseek:
            return "该事件可能产生多方面影响，值得关注。"

        prompt = f"""请分析以下新闻可能产生的影响：

要求：
1. 从政策、市场、行业、社会角度分析
2. 预测短期和中长期影响
3. 长度100-150字
4. 有洞察力
5. 直接输出，不要前缀

新闻标题：
{title}

新闻内容：
{content[:2000]}
"""

        result = self._call_deepseek(prompt, max_tokens=200)
        
        if not result:
            return "该事件可能产生多方面影响，值得关注。"

        return result.strip()

    def generate_keywords(self, articles: List[Dict[str, Any]], top_n: int = 3) -> List[str]:
        """
        提取关键词
        """
        text = ""

        for article in articles:
            title = article.get("title", "") or ""
            summary = article.get("summary", "") or ""
            text += title + " " + summary + " "

        stopwords = [
            "的", "是", "在", "有", "和", "了", "我", "不",
            "人", "都", "一", "一个", "上", "也", "很", "到",
            "说", "要", "去", "你", "会", "着", "没有", "看",
            "好", "自己", "这", "新闻", "报道", "消息", "最新",
            "今日", "发布", "宣布", "表示", "称"
        ]

        import re

        words = re.findall(r'[\u4e00-\u9fa5]{2,}', text)

        word_counts = {}

        for word in words:
            if word not in stopwords and len(word) >= 2:
                word_counts[word] = word_counts.get(word, 0) + 1

        sorted_words = sorted(
            word_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )

        keywords = [word for word, count in sorted_words[:top_n]]

        if not keywords:
            keywords = ["新闻", "资讯", "热点"]

        logger.info(f"Generated keywords: {keywords}")

        return keywords

    def generate_today_sentence(self, articles: List[Dict[str, Any]]) -> str:
        """
        生成今日一句
        """
        if not self.use_deepseek:
            return "今日新闻精彩纷呈"

        text = ""

        for article in articles[:5]:
            if article:
                title = article.get("title", "") or ""
                summary = article.get("summary", "") or ""
                text += f"【{title}】{summary}\n"

        prompt = f"""请根据以下今日新闻生成一句编辑式总结：

要求：
1. 简短、有判断力、有洞察
2. 长度20-50字
3. 有观点，不要废话
4. 直接输出

今日新闻：
{text}
"""

        result = self._call_deepseek(prompt, max_tokens=100)
        
        if not result:
            return "今日新闻精彩纷呈"

        return result.strip()

    def summarize_articles(self, articles: List[Dict[str, Any]], is_breaking: bool = False) -> List[Dict[str, Any]]:
        """
        批量生成摘要（支持强制重生成）
        """
        results = []

        summary_config = self.config.get("summary", {})
        force_regenerate = summary_config.get("force_regenerate", False)

        logger.info(f"Force regenerate summaries: {force_regenerate}")

        for article in articles:
            if not article:
                continue

            article_id = article.get("id", "N/A")
            old_summary = article.get("summary", "")

            if force_regenerate or not old_summary:
                logger.info(f"Generating NEW summary for article {article_id}")

                summary = self.generate_summary(
                    article["title"],
                    article["content"],
                    is_breaking
                )

                if article.get("id"):
                    self.database.update_article_summary(
                        article["id"],
                        summary
                    )

                article["summary"] = summary

                logger.info(
                    f"Generated summary for article {article_id}: {summary[:80]}"
                )

            else:
                logger.info(
                    f"Using EXISTING summary for article {article_id}"
                )

            results.append(article)

        return results

    def summarize_by_category(self, articles_by_category: Dict[str, List[Dict[str, Any]]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        按分类生成摘要
        """
        results = {}

        for category, articles in articles_by_category.items():
            if articles:
                # 第一篇重点摘要
                if articles[0]:
                    articles[0] = self.summarize_articles(
                        [articles[0]],
                        is_breaking=True
                    )[0]

                # 其余普通摘要
                if len(articles) > 1:
                    articles[1:] = self.summarize_articles(
                        articles[1:],
                        is_breaking=False
                    )

            results[category] = articles

        logger.info(
            f"Summarized articles for {len(articles_by_category)} categories"
        )

        return results
