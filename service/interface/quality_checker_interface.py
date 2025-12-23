#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
质量检核服务接口
"""

from abc import ABC, abstractmethod
import pandas as pd
from .base_service import BaseService

class IQualityCheckerService(BaseService, ABC):
    """
    质量检核服务接口
    """
    
    @abstractmethod
    def check_quality(self, interview_opinions: pd.DataFrame, 
                     opinion_column: str = "面试意见",
                     position_type: str = "general",
                     use_semantic: bool = True,
                     keyword_threshold: float = None,
                     semantic_threshold: float = None,
                     parallel: bool = True,
                     max_workers: int = None,
                     show_progress: bool = True) -> pd.DataFrame:
        """
        检查面试意见质量
        
        Args:
            interview_opinions: 包含面试意见的DataFrame
            opinion_column: 面试意见所在列名
            position_type: 岗位类型
            use_semantic: 是否使用语义相似度
            keyword_threshold: 关键词覆盖率阈值
            semantic_threshold: 语义相似度阈值
            parallel: 是否使用并行处理
            max_workers: 并行工作线程数
            show_progress: 是否显示处理进度
            
        Returns:
            添加质量检核结果的DataFrame
        """
        pass