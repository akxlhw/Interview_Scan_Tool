#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
质量检核规则
"""

from abc import ABC, abstractmethod
from typing import List, Optional

class IQualityCheckRule(ABC):
    """
    质量检核规则接口，定义质量检核的规则
    """
    
    @abstractmethod
    def check(self, text: str, position_type: str = "general") -> bool:
        """
        检查文本是否符合质量要求
        
        Args:
            text: 要检查的文本
            position_type: 岗位类型
            
        Returns:
            是否符合质量要求
        """
        pass
    
    @abstractmethod
    def get_rule_name(self) -> str:
        """
        获取规则名称
        
        Returns:
            规则名称
        """
        pass
    
    @abstractmethod
    def get_rule_description(self) -> str:
        """
        获取规则描述
        
        Returns:
            规则描述
        """
        pass
    
    @abstractmethod
    def get_violation_reason(self) -> str:
        """
        获取违反规则的原因
        
        Returns:
            违反规则的原因
        """
        pass

class WordCountRule(IQualityCheckRule):
    """
    字数规则，检查文本字数是否符合要求
    """
    
    def __init__(self, min_word_count: int = 60):
        """
        初始化字数规则
        
        Args:
            min_word_count: 最小字数要求
        """
        self.min_word_count = min_word_count
        self._violation_reason = ""
    
    def check(self, text: str, position_type: str = "general") -> bool:
        """
        检查文本字数是否符合要求
        
        Args:
            text: 要检查的文本
            position_type: 岗位类型
            
        Returns:
            是否符合字数要求
        """
        word_count = len(text) if text else 0
        is_valid = word_count >= self.min_word_count
        if not is_valid:
            self._violation_reason = f"面试意见字数不足{self.min_word_count}字，当前字数为{word_count}字"
        return is_valid
    
    def get_rule_name(self) -> str:
        """
        获取规则名称
        
        Returns:
            规则名称
        """
        return "字数规则"
    
    def get_rule_description(self) -> str:
        """
        获取规则描述
        
        Returns:
            规则描述
        """
        return f"面试意见字数必须不少于{self.min_word_count}字"
    
    def get_violation_reason(self) -> str:
        """
        获取违反规则的原因
        
        Returns:
            违反规则的原因
        """
        return self._violation_reason

class StrongKeywordRule(IQualityCheckRule):
    """
    强相关关键词规则，检查文本中强相关关键词的数量是否符合要求
    """
    
    def __init__(self, min_strong_keyword_count: int = 2):
        """
        初始化强相关关键词规则
        
        Args:
            min_strong_keyword_count: 最小强相关关键词数量要求
        """
        self.min_strong_keyword_count = min_strong_keyword_count
        self._violation_reason = ""
        self._strong_keywords = []
    
    def check(self, text: str, position_type: str = "general", strong_keywords: List[str] = None) -> bool:
        """
        检查文本中强相关关键词的数量是否符合要求
        
        Args:
            text: 要检查的文本
            position_type: 岗位类型
            strong_keywords: 强相关关键词列表
            
        Returns:
            是否符合强相关关键词数量要求
        """
        if not strong_keywords:
            return True
        
        matched_keywords = [kw for kw in strong_keywords if kw in text]
        self._strong_keywords = matched_keywords
        is_valid = len(matched_keywords) >= self.min_strong_keyword_count
        if not is_valid:
            self._violation_reason = f"强相关关键词匹配数量不足{self.min_strong_keyword_count}个，当前匹配{len(matched_keywords)}个"
        return is_valid
    
    def get_rule_name(self) -> str:
        """
        获取规则名称
        
        Returns:
            规则名称
        """
        return "强相关关键词规则"
    
    def get_rule_description(self) -> str:
        """
        获取规则描述
        
        Returns:
            规则描述
        """
        return f"面试意见中必须包含至少{self.min_strong_keyword_count}个强相关关键词"
    
    def get_violation_reason(self) -> str:
        """
        获取违反规则的原因
        
        Returns:
            违反规则的原因
        """
        return self._violation_reason
    
    def get_matched_keywords(self) -> List[str]:
        """
        获取匹配的强相关关键词
        
        Returns:
            匹配的强相关关键词列表
        """
        return self._strong_keywords