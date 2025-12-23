#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
查重服务接口
"""

from abc import ABC, abstractmethod
import pandas as pd
from .base_service import BaseService

class IDuplicateCheckerService(BaseService, ABC):
    """
    查重服务接口
    """
    
    @abstractmethod
    def check_duplicates(self, data: pd.DataFrame, model, progress_callback=None):
        """
        检查面试意见重复
        
        Args:
            data: 面试数据
            model: 嵌入模型
            progress_callback: 进度回调函数
            
        Returns:
            查重结果，包含self_copy和other_copy两个DataFrame
        """
        pass