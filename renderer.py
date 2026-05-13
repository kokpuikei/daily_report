import logging
from typing import List, Dict, Any, Optional
from datetime import date

logger = logging.getLogger(__name__)


class HTMLRenderer:
    """HTML渲染模块 - 生成极简风格的日报HTML"""
    
    def __init__(self):
        self.category_names = {
            'politics': '时政',
            'finance': '财经',
            'culture': '文化',
            'technology': '科技',
            'lifestyle': '生活'
        }
    
    def _get_weekday(self, d: date) -> str:
        """获取星期几"""
        weekdays = ['一', '二', '三', '四', '五', '六', '日']
        return weekdays[d.weekday()]
    
    def render_header(self, report_date: date) -> str:
        """渲染顶部头部"""
        date_str = report_date.strftime('%Y.%m.%d')
        weekday = self._get_weekday(report_date)
        
        return f'''
        <div class="header">
            <h1>每日精选日报</h1>
            <div class="date">{date_str}｜星期{weekday}</div>
        </div>
        '''
    
    def render_breaking_news(self, article: Dict[str, Any]) -> str:
        """渲染今日头条"""
        title = article.get('title', '')
        summary = article.get('summary', '')
        impact = article.get('impact_analysis', '')
        link = article.get('link', '#')
        source = article.get('account_name', '未知')
        
        return f'''
        <div class="breaking-news">
            <div class="breaking-label">今日头条</div>
            <h2><a href="{link}" target="_blank">{title}</a></h2>
            <p class="summary">{summary}</p>
            <div class="impact">
                <div class="impact-label">影响分析</div>
                <p>{impact}</p>
            </div>
            <p class="source">来源：{source}</p>
        </div>
        '''
    
    def render_category(self, category: str, articles: List[Dict[str, Any]]) -> str:
        """渲染栏目内容"""
        category_name = self.category_names.get(category, category)
        
        # 重点新闻
        breaking_html = ''
        if articles and len(articles) > 0 and articles[0]:
            article = articles[0]
            breaking_html = f'''
            <div class="breaking-item">
                <div class="breaking-badge">重点</div>
                <h3><a href="{article.get('link', '#')}" target="_blank">{article.get('title', '')}</a></h3>
                <p class="summary">{article.get('summary', '')}</p>
                <p class="source">来源：{article.get('account_name', '未知')}</p>
            </div>
            '''
        
        # 快讯
        flash_html = ''
        if len(articles) > 1:
            flash_items = []
            for article in articles[1:3]:  # 最多2条快讯
                if article:
                    flash_items.append(f'''
                    <div class="flash-item">
                        <h4><a href="{article.get('link', '#')}" target="_blank">{article.get('title', '')}</a></h4>
                        <p class="flash-summary">{article.get('summary', '')}</p>
                    </div>
                    ''')
            if flash_items:
                flash_html = f'''
                <div class="flash-news">
                    <div class="flash-label">快讯</div>
                    {''.join(flash_items)}
                </div>
                '''
        
        return f'''
        <div class="category">
            <h2 class="category-title">{category_name}</h2>
            {breaking_html}
            {flash_html}
        </div>
        '''
    
    def render_today_sentence(self, sentence: str) -> str:
        """渲染今日一句"""
        return f'''
        <div class="today-sentence">
            <p>{sentence}</p>
        </div>
        '''
    
    def render_footer(self) -> str:
        """渲染页脚"""
        return f'''
        <div class="footer">
            <p>本日报由 Daily Briefing Agent 自动生成</p>
            <p class="copyright">Copyright 2024 Daily Briefing Agent</p>
        </div>
        '''
    
    def render_html(self, 
                   articles_by_category: Dict[str, List[Dict[str, Any]]], 
                   report_date: date,
                   keywords: List[str],
                   breaking_news: Optional[Dict[str, Any]] = None,
                   today_sentence: str = "") -> str:
        """渲染完整的HTML页面"""
        
        # 头部
        header_html = self.render_header(report_date)
        
        # 今日头条
        breaking_html = ''
        if breaking_news:
            breaking_html = self.render_breaking_news(breaking_news)
        
        # 各个栏目
        categories_html = ''
        for category in ['politics', 'finance', 'culture', 'technology', 'lifestyle']:
            articles = articles_by_category.get(category, [])
            if articles:
                categories_html += self.render_category(category, articles)
        
        # 今日一句
        sentence_html = ''
        if today_sentence:
            sentence_html = self.render_today_sentence(today_sentence)
        
        # 页脚
        footer_html = self.render_footer()
        
        # 完整HTML
        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>每日精选日报 - {report_date.strftime('%Y年%m月%d日')}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            max-width: 600px;
            margin: 0 auto;
            padding: 16px;
            background-color: #f7f8fa;
            line-height: 1.6;
        }}
        .header {{
            background: white;
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 20px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 28px;
            font-weight: bold;
            color: #222222;
            margin-bottom: 8px;
        }}
        .header .date {{
            font-size: 15px;
            color: #555555;
        }}
        .breaking-news {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 20px;
            color: white;
        }}
        .breaking-label {{
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 8px;
            opacity: 0.9;
        }}
        .breaking-news h2 {{
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 12px;
        }}
        .breaking-news h2 a {{
            color: white;
            text-decoration: none;
        }}
        .breaking-news h2 a:hover {{
            text-decoration: underline;
        }}
        .breaking-news .summary {{
            font-size: 15px;
            margin-bottom: 12px;
            opacity: 0.95;
        }}
        .breaking-news .impact {{
            background: rgba(255, 255, 255, 0.15);
            border-radius: 8px;
            padding: 12px;
            margin-bottom: 12px;
        }}
        .breaking-news .impact-label {{
            font-size: 12px;
            font-weight: bold;
            margin-bottom: 6px;
        }}
        .breaking-news .impact p {{
            font-size: 14px;
            opacity: 0.95;
        }}
        .breaking-news .source {{
            font-size: 12px;
            opacity: 0.8;
        }}
        .category {{
            background: white;
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 20px;
        }}
        .category-title {{
            font-size: 24px;
            font-weight: bold;
            color: #222222;
            margin-bottom: 16px;
            padding-bottom: 8px;
            border-bottom: 1px solid #eaeaea;
        }}
        .breaking-item {{
            margin-bottom: 16px;
        }}
        .breaking-badge {{
            display: inline-block;
            background: #ff6b6b;
            color: white;
            font-size: 10px;
            font-weight: bold;
            padding: 2px 8px;
            border-radius: 4px;
            margin-bottom: 8px;
        }}
        .breaking-item h3 {{
            font-size: 20px;
            font-weight: 600;
            color: #222222;
            margin-bottom: 8px;
        }}
        .breaking-item h3 a {{
            color: #222222;
            text-decoration: none;
        }}
        .breaking-item h3 a:hover {{
            color: #667eea;
        }}
        .breaking-item .summary {{
            font-size: 15px;
            color: #555555;
            margin-bottom: 8px;
        }}
        .breaking-item .source {{
            font-size: 12px;
            color: #999999;
        }}
        .flash-news {{
            border-top: 1px solid #eaeaea;
            padding-top: 16px;
        }}
        .flash-label {{
            font-size: 12px;
            font-weight: bold;
            color: #999999;
            margin-bottom: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .flash-item {{
            margin-bottom: 12px;
        }}
        .flash-item:last-child {{
            margin-bottom: 0;
        }}
        .flash-item h4 {{
            font-size: 16px;
            font-weight: 600;
            color: #222222;
            margin-bottom: 4px;
        }}
        .flash-item h4 a {{
            color: #222222;
            text-decoration: none;
        }}
        .flash-item h4 a:hover {{
            color: #667eea;
        }}
        .flash-summary {{
            font-size: 14px;
            color: #555555;
        }}
        .today-sentence {{
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            text-align: center;
            border-left: 4px solid #667eea;
        }}
        .today-sentence p {{
            font-size: 16px;
            color: #222222;
            font-style: italic;
            line-height: 1.8;
        }}
        .footer {{
            text-align: center;
            padding: 16px;
            color: #999999;
        }}
        .footer p {{
            font-size: 12px;
            margin-bottom: 4px;
        }}
        .footer .copyright {{
            font-size: 11px;
            opacity: 0.7;
        }}
    </style>
</head>
<body>
    {header_html}
    {breaking_html}
    {categories_html}
    {sentence_html}
    {footer_html}
</body>
</html>'''
        return html
    
    def render_daily_report(self, 
                           articles_by_category: Dict[str, List[Dict[str, Any]]],
                           report_date: date,
                           keywords: List[str],
                           breaking_news: Optional[Dict[str, Any]] = None,
                           today_sentence: str = "") -> str:
        """渲染日报"""
        return self.render_html(articles_by_category, report_date, keywords, breaking_news, today_sentence)
