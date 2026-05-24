import logging
from typing import List, Dict, Any, Optional
from database import Database
from scorer import NewsScorer
from filter import AdFilter

logger = logging.getLogger(__name__)


class ArticleSelector:
    """文章选择器 - 整合评分和过滤，选择每日精选内容"""
    
    def __init__(self, config: Dict[str, Any], database: Database):
        self.config = config
        self.database = database
        self.scorer = NewsScorer()
        self.ad_filter = AdFilter()
        self.categories = ['politics', 'finance', 'culture', 'technology', 'lifestyle']
    
    def score_and_filter_articles(self, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        对文章列表进行评分和过滤
        :param articles: 文章列表
        :return: 过滤后的评分文章列表
        """
        from datetime import datetime
        
        # 先过滤广告内容
        filtered = self.ad_filter.filter_articles(articles)
        
        # 获取当前时间
        now = datetime.now()
        
        # 对剩余文章评分
        scored = []
        for article in filtered:
            score = self.scorer.score(article)
            
            # 计算时间衰减因子（最近24小时权重最高）
            time_score = 0
            pub_time = article.get('pub_time')
            if pub_time:
                try:
                    # 解析发布时间
                    if isinstance(pub_time, str):
                        pub_datetime = datetime.strptime(pub_time, '%Y-%m-%d %H:%M:%S')
                    else:
                        pub_datetime = pub_time
                    
                    # 计算时间差（小时）
                    time_diff = (now - pub_datetime).total_seconds() / 3600
                    
                    # 时间衰减公式：使用线性衰减，确保14天内的文章仍有明显时间差异
                    max_time_score = 20
                    min_time_score = 1
                    
                    # 线性衰减：14天(336小时)内从20分线性降到1分
                    decay_window_hours = 336  # 14天
                    if time_diff <= decay_window_hours:
                        time_score = max_time_score - ((time_diff / decay_window_hours) * (max_time_score - min_time_score))
                    else:
                        time_score = min_time_score
                    
                    time_score = round(time_score, 1)
                except:
                    time_score = 5  # 解析失败给默认值
            
            # 综合分数 = 内容评分 + 时间评分
            final_score = score + time_score
            article['score'] = score
            article['final_score'] = final_score
            self.database.update_article_score(article['id'], score)
            scored.append(article)
            logger.debug(f"Scored article {article['id']}: {article['title'][:30]}... -> score={score}, time_score={time_score}, final={final_score}")
        
        # 按综合分数排序
        scored.sort(key=lambda x: x.get('final_score', x.get('score', 0)), reverse=True)
        
        return scored
    
    def select_top_articles_for_category(self,
                                        category: str,
                                        start_date: Optional[Any] = None,
                                        end_date: Optional[Any] = None,
                                        report_date: Optional[Any] = None,
                                        top_n: int = 3) -> List[Dict[str, Any]]:
        """
        选择某个栏目的顶级文章。
        规则：如果某个公众号在 report_date 当天有更新，必须至少放一篇其当天更新的文章；
        不足 top_n 时，用该栏目日期范围内的其他文章（含往期）按分数填补。
        :param category: 栏目名称
        :param start_date: 开始日期
        :param end_date: 结束日期
        :param report_date: 判断"当天"的基准日期，默认取 end_date 或今天
        :param top_n: 选择数量（1条重点 + 2条快讯 = 3条）
        :return: 顶级文章列表
        """
        from datetime import datetime, date

        # 获取该栏目的所有文章
        articles = self.database.get_articles_by_category(category, start_date, end_date)

        if not articles:
            logger.info(f"No articles found for category: {category}")
            return []

        # 评分和过滤
        scored_articles = self.score_and_filter_articles(articles)

        # 确定 report_date
        if report_date is None:
            if end_date is not None:
                if isinstance(end_date, datetime):
                    report_date = end_date.date()
                else:
                    try:
                        report_date = datetime.strptime(str(end_date)[:10], '%Y-%m-%d').date()
                    except (ValueError, TypeError):
                        report_date = date.today()
            else:
                report_date = date.today()
        elif isinstance(report_date, datetime):
            report_date = report_date.date()

        # 按公众号分组，收集 report_date 当天更新的文章
        today_articles_by_account: Dict[str, List[Dict[str, Any]]] = {}
        for article in scored_articles:
            pub_time = article.get('pub_time')
            if not pub_time:
                continue
            try:
                if isinstance(pub_time, str):
                    pub_datetime = datetime.strptime(pub_time, '%Y-%m-%d %H:%M:%S')
                elif isinstance(pub_time, datetime):
                    pub_datetime = pub_time
                else:
                    continue

                if pub_datetime.date() == report_date:
                    account = article.get('account_name')
                    if account:
                        today_articles_by_account.setdefault(account, []).append(article)
            except (ValueError, TypeError):
                continue

        # 从当天有更新的公众号中各选一篇分数最高的（已按 final_score 降序）
        selected: List[Dict[str, Any]] = []
        selected_ids = set()
        for account, acc_articles in today_articles_by_account.items():
            top_article = acc_articles[0]
            selected.append(top_article)
            selected_ids.add(top_article['id'])
            logger.info(
                f"Mandatory pick for {category}/{account} on {report_date}: "
                f"{top_article['title'][:30]}... (final_score: {top_article.get('final_score', 0)})"
            )

        # 若不足 top_n，从剩余文章中按分数补充
        if len(selected) < top_n:
            remaining = [a for a in scored_articles if a['id'] not in selected_ids]
            needed = top_n - len(selected)
            selected.extend(remaining[:needed])

        # 标记为已选择
        for article in selected:
            self.database.mark_article_selected(article['id'], True)

        logger.info(
            f"Selected {len(selected)} articles for category: {category} "
            f"(mandatory today: {len(today_articles_by_account)})"
        )
        return selected
    
    def select_all_top_articles(self,
                               start_date: Optional[Any] = None,
                               end_date: Optional[Any] = None,
                               report_date: Optional[Any] = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        选择所有栏目的顶级文章
        :param start_date: 开始日期
        :param end_date: 结束日期
        :param report_date: 判断"当天"的基准日期
        :return: 按栏目组织的顶级文章
        """
        self.database.clear_selection()

        results = {}
        for category in self.categories:
            top_articles = self.select_top_articles_for_category(
                category,
                start_date,
                end_date,
                report_date,
                top_n=3  # 1条重点 + 2条快讯
            )
            results[category] = top_articles

        logger.info("Selected top articles for all categories")
        return results
    
    def select_breaking_news(self,
                            start_date: Optional[Any] = None,
                            end_date: Optional[Any] = None) -> Optional[Dict[str, Any]]:
        """
        选择今日头条（所有文章中评分最高的）
        :param start_date: 开始日期
        :param end_date: 结束日期
        :return: 评分最高的文章
        """
        all_articles = []
        
        # 获取所有栏目的文章
        for category in self.categories:
            articles = self.database.get_articles_by_category(category, start_date, end_date)
            all_articles.extend(articles)
        
        if not all_articles:
            logger.info("No articles found for breaking news")
            return None
        
        # 评分和过滤
        scored_articles = self.score_and_filter_articles(all_articles)
        
        if not scored_articles:
            return None
        
        # 返回评分最高的一篇
        top_article = scored_articles[0]
        logger.info(f"Selected breaking news: {top_article['title']} (score: {top_article['score']})")
        
        return top_article
    
    def get_all_scored_articles(self,
                               start_date: Optional[Any] = None,
                               end_date: Optional[Any] = None) -> List[Dict[str, Any]]:
        """
        获取所有已评分的文章（用于生成关键词和今日一句）
        :param start_date: 开始日期
        :param end_date: 结束日期
        :return: 所有已评分文章列表
        """
        all_articles = []
        
        for category in self.categories:
            articles = self.database.get_articles_by_category(category, start_date, end_date)
            all_articles.extend(articles)
        
        # 评分和过滤
        scored_articles = self.score_and_filter_articles(all_articles)
        
        return scored_articles
