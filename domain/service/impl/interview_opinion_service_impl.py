#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见领域服务实现
"""

from typing import List, Dict
from domain.entity.interview_opinion import InterviewOpinion
from domain.service.interview_opinion_service import IInterviewOpinionService
from domain.rule.quality_check_rule import WordCountRule, StrongKeywordRule
from service.keyword.keyword_matcher import KeywordMatcher
from service.keyword.keyword_loader import KeywordLoader
from service.quality.quality_checker import QualityChecker
from service.duplicate_checker import DuplicateChecker
from service.consistency_checker import ConsistencyChecker

class InterviewOpinionServiceImpl(IInterviewOpinionService):
    """
    面试意见领域服务实现，处理核心业务逻辑
    """
    
    def __init__(self, repository=None):
        """
        初始化面试意见领域服务
        
        Args:
            repository: 面试意见仓储
        """
        self.repository = repository
        self.keyword_loader = KeywordLoader()
        self.keyword_matcher = KeywordMatcher()
        self.quality_checker = QualityChecker()
        self.duplicate_checker = DuplicateChecker()
        self.consistency_checker = ConsistencyChecker()
    
    def check_quality(self, opinion: InterviewOpinion, position_type: str = "general") -> InterviewOpinion:
        """
        检查面试意见质量
        
        Args:
            opinion: 面试意见实体
            position_type: 岗位类型
            
        Returns:
            包含质量检核结果的面试意见实体
        """
        # 检查质量
        result = self.quality_checker.check_quality(
            interview_opinions=opinion.opinion,
            position_type=position_type
        )
        
        # 更新面试意见实体
        opinion.add_quality_result(
            result="合格",  # 简化实现，实际应该从质量检核结果中获取
            negative_keywords="",
            negative_keyword_count=0,
            strong_keyword_count=0
        )
        
        return opinion
    
    def check_consistency(self, opinion: InterviewOpinion) -> InterviewOpinion:
        """
        检查面试意见一致性
        
        Args:
            opinion: 面试意见实体
            
        Returns:
            包含一致性检查结果的面试意见实体
        """
        # 检查一致性
        # 简化实现，实际应该调用一致性检查器
        opinion.add_consistency_result(result="合格")
        
        return opinion
    
    def check_duplicate(self, opinions: List[InterviewOpinion]) -> Dict[str, List[Dict]]:
        """
        检查面试意见重复
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            查重结果，包含self_copy和other_copy两个列表
        """
        # 简化实现，实际应该调用查重服务
        return {
            "self_copy": [],
            "other_copy": []
        }