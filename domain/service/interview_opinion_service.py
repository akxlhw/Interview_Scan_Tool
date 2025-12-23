#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见领域服务
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict
from ..entity.interview_opinion import InterviewOpinion

class IInterviewOpinionService(ABC):
    """
    面试意见领域服务接口
    """
    
    @abstractmethod
    def check_quality(self, opinion: InterviewOpinion, position_type: str = "general") -> InterviewOpinion:
        """
        检查面试意见质量
        
        Args:
            opinion: 面试意见实体
            position_type: 岗位类型
            
        Returns:
            包含质量检核结果的面试意见实体
        """
        pass
    
    @abstractmethod
    def check_consistency(self, opinion: InterviewOpinion) -> InterviewOpinion:
        """
        检查面试意见一致性
        
        Args:
            opinion: 面试意见实体
            
        Returns:
            包含一致性检查结果的面试意见实体
        """
        pass
    
    @abstractmethod
    def check_duplicate(self, opinions: List[InterviewOpinion]) -> Dict[str, List[Dict]]:
        """
        检查面试意见重复
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            查重结果，包含self_copy和other_copy两个列表
        """
        pass