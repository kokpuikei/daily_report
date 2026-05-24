import os
import sys
import logging
import yaml
from datetime import datetime, timedelta, date
from typing import Dict, Any, Optional

from database import Database
from fetcher import RSSFetcher
from selector import ArticleSelector
from summarizer import Summarizer
from renderer import HTMLRenderer
from mailer import EmailSender
from scheduler import TaskScheduler

logger = logging.getLogger(__name__)


class DailyBriefingAgent:
    def __init__(self, config_path: str = 'config.yaml'):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = os.path.join(self.base_dir, config_path)

        self.config = self._load_config()
        self._setup_logging()

        self.database = Database(self._get_db_path())
        self.fetcher = RSSFetcher(self.config, self.database)
        self.selector = ArticleSelector(self.config, self.database)
        self.summarizer = Summarizer(self.config, self.database)
        self.renderer = HTMLRenderer()
        self.email_sender = EmailSender(self.config)
        self.scheduler = TaskScheduler(self.config)

    def _load_config(self) -> Dict[str, Any]:
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            logger.info(f"Configuration loaded from {self.config_path}")
            return config

        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            raise

        except yaml.YAMLError as e:
            logger.error(f"Failed to parse configuration: {e}")
            raise

    def _setup_logging(self) -> None:
        log_config = self.config.get('logging', {})

        log_level = getattr(
            logging,
            log_config.get('level', 'INFO')
        )

        log_format = log_config.get(
            'format',
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

        log_file = log_config.get(
            'file',
            'logs/daily_briefing.log'
        )

        if not os.path.isabs(log_file):
            log_file = os.path.join(
                self.base_dir,
                log_file
            )

        os.makedirs(
            os.path.dirname(log_file),
            exist_ok=True
        )

        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[
                logging.FileHandler(
                    log_file,
                    encoding='utf-8'
                ),
                logging.StreamHandler(sys.stdout)
            ]
        )

    def _get_db_path(self) -> str:
        db_config = self.config.get('database', {})
        db_path = db_config.get(
            'path',
            'data/daily_briefing.db'
        )

        if not os.path.isabs(db_path):
            db_path = os.path.join(
                self.base_dir,
                db_path
            )

        os.makedirs(
            os.path.dirname(db_path),
            exist_ok=True
        )

        return db_path

    def fetch_all_feeds(self) -> Dict[str, int]:
        logger.info("=" * 50)
        logger.info("Starting feed fetching process")
        logger.info("=" * 50)

        self.fetcher.sync_accounts_from_config()
        results = self.fetcher.fetch_all_feeds()

        logger.info(
            f"Feed fetching completed. Results: {results}"
        )

        return results

    def _select_with_fallback(
        self,
        report_date: date
    ):
        """
        选稿回退机制：
        今日 -> 最近3天 -> 最近7天
        """

        fallback_windows = [
            0,   # 今天
            3,   # 最近3天
            7    # 最近7天
        ]

        for days in fallback_windows:
            if days == 0:
                start_datetime = datetime.combine(
                    report_date,
                    datetime.min.time()
                )
                end_datetime = datetime.combine(
                    report_date,
                    datetime.max.time()
                )

                logger.info(
                    f"Trying report range: TODAY ({start_datetime} ~ {end_datetime})"
                )

            else:
                end_datetime = datetime.now()
                start_datetime = end_datetime - timedelta(days=days)

                logger.info(
                    f"Trying fallback range: LAST {days} DAYS ({start_datetime} ~ {end_datetime})"
                )

            selected_articles = self.selector.select_all_top_articles(
                start_datetime,
                end_datetime,
                report_date
            )

            total_articles = sum(
                len(v)
                for v in selected_articles.values()
            )

            if total_articles > 0:
                logger.info(
                    f"Found {total_articles} articles in fallback window: {days} day(s)"
                )
                return selected_articles, start_datetime, end_datetime

        logger.warning("No articles found in any fallback window")

        return {}, None, None

    def generate_daily_report(
        self,
        report_date: Optional[date] = None
    ) -> Optional[Dict[str, Any]]:

        logger.info("=" * 50)
        logger.info("Starting daily report generation")
        logger.info("=" * 50)

        if report_date is None:
            report_date = date.today()

        # 核心：带回退机制选稿
        selected_articles, start_datetime, end_datetime = (
            self._select_with_fallback(report_date)
        )

        if not start_datetime or not end_datetime:
            logger.error("No available articles for report generation")
            return None

        # 今日头条
        breaking_news = self.selector.select_breaking_news(
            start_datetime,
            end_datetime
        )

        # 摘要生成
        summarized_articles = self.summarizer.summarize_by_category(
            selected_articles
        )

        # 今日头条摘要+影响分析
        if breaking_news:
            breaking_news['summary'] = (
                self.summarizer.generate_summary(
                    breaking_news['title'],
                    breaking_news['content'],
                    is_breaking=True
                )
            )

            breaking_news['impact_analysis'] = (
                self.summarizer.generate_impact_analysis(
                    breaking_news['title'],
                    breaking_news['content']
                )
            )

        # 获取所有文章（用于关键词和今日一句）
        all_scored_articles = (
            self.selector.get_all_scored_articles(
                start_datetime,
                end_datetime
            )
        )

        # 今日关键词
        keywords = self.summarizer.generate_keywords(
            all_scored_articles,
            top_n=3
        )

        # 今日一句
        today_sentence = self.summarizer.generate_today_sentence(
            all_scored_articles
        )

        # HTML渲染
        html_content = self.renderer.render_daily_report(
            summarized_articles,
            report_date,
            keywords,
            breaking_news,
            today_sentence
        )

        # 邮件发送
        date_str = report_date.strftime(
            '%Y年%m月%d日'
        )

        email_sent = self.email_sender.send_daily_report(
            html_content,
            date_str
        )

        if email_sent:
            logger.info(
                "Daily report sent successfully"
            )
        else:
            logger.error(
                "Failed to send daily report email"
            )

        report_info = {
            'date': report_date.strftime('%Y-%m-%d'),
            'html_content': html_content,
            'articles_by_category': summarized_articles,
            'breaking_news': breaking_news,
            'keywords': keywords,
            'today_sentence': today_sentence,
            'email_sent': email_sent
        }

        return report_info

    def run_fetcher(self) -> None:
        try:
            self.fetch_all_feeds()
        except Exception as e:
            logger.error(f"Fetcher failed: {e}")
            raise

    def run_daily_report(self) -> None:
        try:
            self.generate_daily_report()
        except Exception as e:
            logger.error(
                f"Daily report generation failed: {e}"
            )
            raise


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py [fetch|report]")
        print("  fetch  - Fetch all RSS feeds")
        print("  report - Generate and send daily report")
        sys.exit(1)

    command = sys.argv[1].lower()
    agent = DailyBriefingAgent()

    if command == 'fetch':
        agent.run_fetcher()

    elif command == 'report':
        agent.run_daily_report()

    else:
        print(f"Unknown command: {command}")
        print("Usage: python main.py [fetch|report]")
        sys.exit(1)


if __name__ == '__main__':
    main()