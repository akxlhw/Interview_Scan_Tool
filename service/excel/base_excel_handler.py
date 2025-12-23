#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
基础Excel处理类
"""

import pandas as pd
import logging
from ..interface.excel_handler_interface import IExcelHandlerService
from ..utils import ErrorHandler, logger

class BaseExcelHandler(IExcelHandlerService):
    """
    基础Excel处理类，提供通用的Excel读写功能
    """
    
    def __init__(self):
        """
        初始化基础Excel处理类
        """
        self.name = "BaseExcelHandler"
    
    def initialize(self):
        """
        初始化服务
        """
        logger.info(f"初始化 {self.get_name()} 服务")
    
    def get_name(self) -> str:
        """
        获取服务名称
        
        Returns:
            服务名称
        """
        return self.name
    
    @ErrorHandler.handle_exception
    def read(self, file_path: str) -> pd.DataFrame:
        """
        读取Excel文件
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            读取的数据DataFrame
        """
        logger.info(f"正在读取Excel文件: {file_path}")
        return pd.read_excel(file_path)
    
    @ErrorHandler.handle_exception
    def write(self, df_or_dict, file_path: str) -> None:
        """
        写入数据到Excel文件（通用实现）
        
        Args:
            df_or_dict: 要写入的数据，可以是DataFrame或字典
            file_path: 输出文件路径
        """
        logger.info(f"正在写入Excel文件: {file_path}")
        
        if isinstance(df_or_dict, pd.DataFrame):
            # 直接写入DataFrame
            df_or_dict.to_excel(file_path, index=False)
        elif isinstance(df_or_dict, dict):
            # 写入字典，每个键对应一个Sheet
            with pd.ExcelWriter(file_path) as writer:
                for sheet_name, df in df_or_dict.items():
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
        else:
            raise ValueError(f"不支持的数据类型: {type(df_or_dict).__name__}")