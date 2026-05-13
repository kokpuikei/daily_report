import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class NewsScorer:
    """新闻评分系统 - 对每条新闻进行多维度评分（0-100分）"""
    
    # 重要性关键词（政策、市场、行业、国际局势、技术趋势）
    IMPORTANCE_KEYWORDS = {
        'policy': ['政策', '法规', '条例', '草案', '改革', '监管', '发改委', '工信部', '央行', '财政部'],
        'market': ['股市', 'A股', '港股', '美股', '指数', 'IPO', '上市', '退市', '融资', '估值'],
        'industry': ['行业', '产业链', '供应链', '产能', '需求', '价格', '销量', '营收', '利润', '亏损'],
        'international': ['美国', '欧盟', '日本', '韩国', '俄罗斯', '乌克兰', 'OPEC', 'G7', 'WTO', '汇率'],
        'technology': ['AI', '人工智能', '芯片', '半导体', '5G', '量子', '数据', '算法', '专利', '技术突破']
    }
    
    # 普适性高分关键词（宏观经济、科技趋势、公共事件）
    UNIVERSAL_HIGH_KEYWORDS = ['宏观', '经济', 'GDP', 'CPI', '通胀', '就业', '消费', '投资', 
                               '科技', '创新', '数字', '互联网', '公共', '社会', '民生', '环保']
    
    # 普适性低分关键词（企业营销、自媒体推广、垂直广告）
    UNIVERSAL_LOW_KEYWORDS = ['公司', '企业', '产品', '服务', '品牌', '发布', '上线', 
                              '优惠', '活动', '限时', '福利', '抽奖', '直播', '带货']
    
    # 信息增量关键词（新变化、新数据、新趋势）
    INCREMENT_KEYWORDS = ['首次', '突破', '新高', '新低', '首次披露', '数据显示', '研究发现', 
                          '预测', '趋势', '变化', '增长', '下降', '上升', '回落', '创新']
    
    def __init__(self):
        pass
    
    def _score_importance(self, title: str, content: str) -> int:
        """
        重要性评分（0-40）
        判断是否影响：政策、市场、行业、国际局势、技术趋势
        """
        score = 0
        text = f"{title} {content}"
        
        # 每个类别最多8分
        for category, keywords in self.IMPORTANCE_KEYWORDS.items():
            matches = sum(1 for kw in keywords if kw in text)
            if matches > 0:
                score += min(8, matches * 2)
        
        return min(40, score)
    
    def _score_universality(self, title: str, content: str) -> int:
        """
        普适性评分（0-20）
        判断是否对普通读者也有意义
        高分：宏观经济、科技趋势、公共事件
        低分：企业营销、自媒体推广、垂直广告
        """
        score = 10  # 基础分
        text = f"{title} {content}"
        
        # 加分项
        high_matches = sum(1 for kw in self.UNIVERSAL_HIGH_KEYWORDS if kw in text)
        score += min(10, high_matches * 2)
        
        # 减分项
        low_matches = sum(1 for kw in self.UNIVERSAL_LOW_KEYWORDS if kw in text)
        score -= min(10, low_matches * 2)
        
        return max(0, min(20, score))
    
    def _score_timeliness(self, pub_time_str: str) -> int:
        """
        时效性评分（0-20）
        发布时间越近分越高，24h内最高
        """
        if not pub_time_str:
            return 10  # 默认中间分
        
        try:
            # 尝试解析常见的时间格式
            pub_time = None
            formats = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d', 
                       '%a, %d %b %Y %H:%M:%S', '%Y/%m/%d %H:%M:%S']
            
            for fmt in formats:
                try:
                    pub_time = datetime.strptime(pub_time_str, fmt)
                    break
                except ValueError:
                    continue
            
            if pub_time is None:
                return 10
            
            now = datetime.now()
            time_diff = now - pub_time
            hours_diff = time_diff.total_seconds() / 3600
            
            if hours_diff <= 24:
                return 20
            elif hours_diff <= 48:
                return 15
            elif hours_diff <= 72:
                return 10
            elif hours_diff <= 168:  # 7天
                return 5
            else:
                return 0
                
        except Exception as e:
            logger.warning(f"Failed to parse publish time: {pub_time_str}")
            return 10
    
    def _score_increment(self, title: str, content: str) -> int:
        """
        信息增量评分（0-20）
        是否提供新的变化、新数据、新趋势
        """
        score = 0
        text = f"{title} {content}"
        
        matches = sum(1 for kw in self.INCREMENT_KEYWORDS if kw in text)
        score = min(20, matches * 4)
        
        return score
    
    def score(self, article: Dict[str, Any]) -> int:
        """
        计算文章总分（0-100）
        :param article: 包含 title, content, pub_time 的文章字典
        :return: 总分
        """
        title = article.get('title', '')
        content = article.get('content', '')
        pub_time = article.get('pub_time', '')
        
        importance = self._score_importance(title, content)
        universality = self._score_universality(title, content)
        timeliness = self._score_timeliness(pub_time)
        increment = self._score_increment(title, content)
        
        total = importance + universality + timeliness + increment
        
        logger.debug(f"Score breakdown for '{title[:30]}...': "
                     f"importance={importance}, universality={universality}, "
                     f"timeliness={timeliness}, increment={increment}, total={total}")
        
        return total
