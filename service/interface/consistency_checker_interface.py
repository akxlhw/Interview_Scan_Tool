#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
一致性检查服务接口
"""

from abc import ABC, abstractmethod
import pandas as pd
from .base_service import BaseService

class IConsistencyCheckerService(BaseService, ABC):
    """
    一致性检查服务接口
    """
    
    @abstractmethod
    def check_consistency(self, interview_data: pd.DataFrame) -> pd.DataFrame:
        """
        检查面试意见一致性
        
        Args:
            interview_data: 面试数据，包含三轮面试的评价和结论
            
        Returns:
            包含一致性检查结果的数据框
        """
        pass
    
    @abstractmethod
    def run_check(self, data: pd.DataFrame) -> dict:
        """
        运行一致性检查
        
        Args:
            data: 输入数据
            
        Returns:
            检查结果，包含result_df、summary等信息
        """
        pass