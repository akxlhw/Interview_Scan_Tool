#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
关键词匹配器，负责关键词匹配和权重计算
"""

import re
import logging
from typing import List, Tuple, Dict
from ..utils import ErrorHandler, logger

class KeywordMatcher:
    """
    关键词匹配器，负责关键词匹配和权重计算
    """
    
    def __init__(self):
        """
        初始化关键词匹配器
        """
        self.name = "KeywordMatcher"
    
    def get_name(self) -> str:
        """
        获取服务名称
        
        Returns:
            服务名称
        """
        return self.name
    
    @ErrorHandler.handle_exception
    def check_keyword_matches(self, text: str, keywords: Dict[str, float]) -> Tuple[List[str], float, float]:
        """
        检查文本中的关键词匹配
        
        Args:
            text: 待检查文本
            keywords: 关键词字典，键为关键词，值为权重
            
        Returns:
            (匹配的关键词列表, 匹配的关键词数量, 加权得分)
        """
        matches = []
        total_weight = sum(keywords.values())
        matched_weight = 0.0
        
        # 对每个关键词进行匹配
        for keyword, weight in keywords.items():
            if self.keyword_match(text, keyword):
                matches.append(keyword)
                matched_weight += weight
        
        # 计算加权覆盖率
        weighted_coverage = matched_weight / max(total_weight, 1)
        
        return matches, len(matches), weighted_coverage
    
    @ErrorHandler.handle_exception
    def keyword_match(self, text: str, keyword: str) -> bool:
        """
        检查文本是否包含关键词（支持模糊匹配）
        
        Args:
            text: 待检查文本
            keyword: 关键词
            
        Returns:
            是否匹配
        """
        # 使用正则表达式进行大小写不敏感的匹配
        pattern = re.compile(re.escape(keyword), re.IGNORECASE)
        return bool(pattern.search(text))
    
    @ErrorHandler.handle_exception
    def filter_keywords_by_weight(self, keywords: Dict[str, float]) -> Tuple[List[str], List[str]]:
        """
        根据权重过滤关键词为强相关和弱相关
        
        Args:
            keywords: 关键词字典，键为关键词，值为权重
            
        Returns:
            (强相关关键词列表, 弱相关关键词列表)
        """
        strong_related = []
        weak_related = []
        
        for keyword, weight in keywords.items():
            if weight == 1.0:
                strong_related.append(keyword)
            elif weight == 0.5:
                weak_related.append(keyword)
        
        return strong_related, weak_related