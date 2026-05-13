import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class AdFilter:
    """广告过滤模块 - 过滤营销内容和低价值文章"""
    
    # 广告关键词列表 - 这些词出现在标题中时直接过滤（更严格的词）
    AD_KEYWORDS_STRICT = [
        '限时',
        '优惠',
        '活动开启',
        '首发',
        '预售',
        '抢购',
        '促销',
        '折扣',
        '福利',
        '免费',
        '报名',
        '直播',
        '带货',
        '课程',
        '培训',
        '沙龙',
        '招商',
        '加盟',
        '代理',
        '入驻',
        '注册',
        '下载',
        'APP',
        '公众号',
        '小程序',
        '二维码',
        '关注',
        '订阅',
        '粉丝',
        '社群',
        '私域',
        '裂变',
        '拉新',
        '转化',
        '变现',
        '干货',
        '收藏',
        '转发',
        '点赞',
        '评论',
    ]
    
    # 营销关键词 - 需要多个才判定为营销
    MARKETING_KEYWORDS = [
        '上线',
        '发布会',
        '正式上线',
        '赋能',
        '助力',
        '解决方案',
        '生态合作',
        '领先', '第一', '顶级', '独家', '唯一', '专业', '权威', '首选',
        '爆款', '热销', '好评', '口碑', '推荐', '精选', '品质', '高端',
        '尊享', '专属', '定制', '匠心', '用心', '极致', '完美', '卓越',
        '创新', '颠覆', '重构', '变革', '升级', '焕新', '全新', '独创',
        '自研', '自主研发', '核心技术', '核心竞争力', '行业领先', '市场领先',
        '技术领先', '全球领先', '国内领先', '行业第一', '市场第一', '龙头',
        '标杆', '引领者', '领导者', '开创者', '先驱', '先行者'
    ]
    
    # 正常新闻关键词 - 如果包含这些词，降低过滤概率
    NEWS_KEYWORDS = [
        '调查', '通报', '声明', '回应', '评论', '分析', '解读', '观察',
        '警告', '预测', '影响', '趋势', '动态', '局势', '政策', '市场',
        '行业', '国际', '全球', '中国', '美国', '欧盟', 'OPEC', '央行',
        '美联储', '会议', '发布', '报告', '数据', '研究', '专家', '学者',
        '教授', '研究员', '记者', '媒体', '报道', '新闻', '资讯', '消息'
    ]
    
    def __init__(self):
        pass
    
    def contains_ad_keywords_strict(self, text: str) -> bool:
        """检查文本是否包含严格广告关键词（直接过滤）"""
        return any(kw in text for kw in self.AD_KEYWORDS_STRICT)
    
    def count_marketing_keywords(self, text: str) -> int:
        """统计营销关键词数量"""
        return sum(1 for kw in self.MARKETING_KEYWORDS if kw in text)
    
    def count_news_keywords(self, text: str) -> int:
        """统计正常新闻关键词数量"""
        return sum(1 for kw in self.NEWS_KEYWORDS if kw in text)
    
    def is_marketing_content(self, title: str, content: str) -> bool:
        """判断是否为营销内容"""
        text = f"{title} {content}"
        
        # 严格广告关键词检测 - 直接过滤
        if self.contains_ad_keywords_strict(text):
            return True
        
        # 营销关键词检测 - 需要多个才判定为营销
        marketing_count = self.count_marketing_keywords(text)
        
        # 正常新闻关键词检测
        news_count = self.count_news_keywords(text)
        
        # 如果正常新闻关键词足够多，即使有营销关键词也不过滤
        if news_count >= 2:
            return False
        
        # 需要多个营销关键词才判定为营销
        if marketing_count >= 3:
            return True
        
        return False
    
    def should_filter(self, article: Dict[str, Any]) -> bool:
        """判断是否应该过滤该文章"""
        title = article.get('title', '')
        content = article.get('content', '')
        
        # 如果标题或内容为空，直接过滤
        if not title or not content:
            return True
        
        # 检查是否为营销内容
        if self.is_marketing_content(title, content):
            logger.debug(f"Filtered marketing content: {title}")
            return True
        
        # 检查内容长度（太短可能是广告或无价值内容）
        if len(content) < 20:
            logger.debug(f"Filtered short content: {title}")
            return True
        
        return False
    
    def filter_articles(self, articles: list) -> list:
        """过滤文章列表"""
        filtered = []
        for article in articles:
            if not self.should_filter(article):
                filtered.append(article)
        logger.info(f"Filtered {len(articles) - len(filtered)} articles out of {len(articles)}")
        return filtered
