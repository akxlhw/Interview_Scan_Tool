#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Excel处理服务接口
"""

from abc import ABC, abstractmethod
import pandas as pd
from .base_service import BaseService

class IExcelHandlerService(BaseService, ABC):
    """
    Excel处理服务接口
    """
    
    @abstractmethod
    def read(self, file_path: str) -> pd.DataFrame:
        """
        读取Excel文件
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            读取的数据DataFrame
        """
        pass
    
    @abstractmethod
    def write(self, df_or_dict, file_path: str) -> None:
        """
        写入数据到Excel文件
        
        Args:
            df_or_dict: 要写入的数据，可以是DataFrame或字典
            file_path: 输出文件路径
        """
        pass