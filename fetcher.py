import feedparser
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from bs4 import BeautifulSoup

from database import Database

logger = logging.getLogger(__name__)


class RSSFetcher:
    """RSS 抓取模块"""

    def __init__(self, config: Dict[str, Any], database: Database):
        self.config = config
        self.database = database
        self.categories = [
            'politics',
            'finance',
            'culture',
            'technology',
            'lifestyle'
        ]

    def clean_html_content(self, html_content: str) -> str:
        """
        清洗 HTML 内容
        """
        if not html_content:
            return ""

        soup = BeautifulSoup(html_content, 'html.parser')

        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text(separator=' ', strip=True)
        text = ' '.join(text.split())

        return text[:5000]

    def parse_pub_time(self, published: str) -> str:
        """
        解析发布时间，失败则返回原值
        """
        if not published:
            return ""

        try:
            parsed = datetime(*feedparser._parse_date(published)[:6])
            return parsed.isoformat()
        except Exception:
            return published

    def parse_entry(
        self,
        entry: feedparser.FeedParserDict,
        account_name: str,
        category: str
    ) -> Optional[Dict[str, Any]]:
        """
        解析单条 RSS 内容
        """
        try:
            title = entry.get('title', 'No Title')
            link = entry.get('link', '')
            published = entry.get('published', '')

            content_html = ""

            if 'summary' in entry:
                content_html = entry['summary']
            elif 'content' in entry and len(entry['content']) > 0:
                content_html = entry['content'][0].get('value', '')

            content = self.clean_html_content(content_html)

            pub_time = self.parse_pub_time(published)

            return {
                'title': title,
                'link': link,
                'pub_time': pub_time,
                'account_name': account_name,
                'category': category,
                'content': content
            }

        except Exception as e:
            logger.error(f"Failed to parse entry: {e}")
            return None

    def fetch_feed(
        self,
        feed_url: str,
        account_name: str,
        category: str
    ) -> int:
        """
        抓取单个 RSS 源
        """
        try:
            logger.info(f"Fetching feed: {feed_url}")

            feed = feedparser.parse(feed_url)

            if feed.bozo:
                logger.warning(
                    f"Feed may have issues: {feed_url} - {feed.bozo_exception}"
                )

            count = 0

            for entry in feed.entries:
                article_data = self.parse_entry(
                    entry,
                    account_name,
                    category
                )

                if not article_data:
                    continue

                # 去重：只插入新文章
                if not self.database.article_exists(
                    article_data['link']
                ):
                    success = self.database.insert_article(
                        **article_data
                    )

                    if success:
                        count += 1
                        logger.debug(
                            f"Inserted article: "
                            f"{article_data['title']}"
                        )

            logger.info(
                f"Fetched {count} new articles "
                f"from {account_name} ({category})"
            )

            return count

        except Exception as e:
            logger.error(
                f"Failed to fetch feed {feed_url}: {e}"
            )
            return 0

    def fetch_all_feeds(self) -> Dict[str, int]:
        """
        抓取所有 RSS 源
        增加 fallback 逻辑：
        如果今天没有新文章，不报错，不清空数据，
        保证 selector 还能用历史数据生成日报
        """
        results = {}
        accounts = self.database.get_all_accounts()

        logger.info(
            f"Starting to fetch {len(accounts)} accounts"
        )

        total_new = 0

        for account in accounts:
            category = account['category']
            feed_url = account['feed_url']
            account_name = account['account_name']

            if account['enabled']:
                count = self.fetch_feed(
                    feed_url,
                    account_name,
                    category
                )

                results[account_name] = count
                total_new += count

        logger.info(
            f"Fetch completed. Total new articles: {total_new}"
        )

        # 核心 fallback：今天没更新也不算失败
        if total_new == 0:
            logger.warning(
                "No new articles fetched today. "
                "Will use existing recent articles as fallback."
            )

        return results

    def sync_accounts_from_config(self) -> None:
        """
        从 config.yaml 同步账号配置到数据库
        """
        accounts_config = self.config.get('accounts', {})

        for category in self.categories:
            category_accounts = accounts_config.get(
                category,
                []
            )

            for acc in category_accounts:
                if acc.get('enabled', True):
                    self.database.insert_account(
                        account_name=acc['name'],
                        category=category,
                        feed_url=acc['feed_url'],
                        enabled=acc.get('enabled', True)
                    )

        logger.info("Accounts synced from config")