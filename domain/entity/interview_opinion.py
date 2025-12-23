#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见实体
"""

from dataclasses import dataclass
from typing import Optional

@dataclass
class InterviewOpinion:
    """
    面试意见实体
    """
    file_number: str          # 应聘档案编号
    candidate_name: str       # 候选人姓名
    department: str           # 招聘部门
    interviewer_name: str     # 面试官姓名
    interviewer_role: str     # 面试官角色
    opinion: str              # 面试意见
    opinion_type: str         # 面试意见类型（专业面试1、专业面试2、业务主管面试）
    conclusion: Optional[str] = None  # 综合评价结论
    quality_result: Optional[str] = None  # 质量检核结果
    consistency_result: Optional[str] = None  # 一致性检查结果
    negative_keywords: Optional[str] = None  # 负向关键词
    negative_keyword_count: int = 0  # 负向关键词个数
    strong_keyword_count: int = 0  # 强相关关键词个数
    word_count: int = 0  # 字数
    
    def __post_init__(self):
        """
        初始化后处理
        """
        self.word_count = len(self.opinion) if self.opinion else 0
    
    def add_quality_result(self, result: str, negative_keywords: str = None, negative_keyword_count: int = 0, strong_keyword_count: int = 0):
        """
        添加质量检核结果
        
        Args:
            result: 质量检核结果
            negative_keywords: 负向关键词
            negative_keyword_count: 负向关键词个数
            strong_keyword_count: 强相关关键词个数
        """
        self.quality_result = result
        self.negative_keywords = negative_keywords
        self.negative_keyword_count = negative_keyword_count
        self.strong_keyword_count = strong_keyword_count
    
    def add_consistency_result(self, result: str):
        """
        添加一致性检查结果
        
        Args:
            result: 一致性检查结果
        """
        self.consistency_result = result
    
    def is_qualified(self) -> bool:
        """
        判断面试意见是否合格
        
        Returns:
            是否合格
        """
        return self.quality_result == "合格" and self.consistency_result == "合格"