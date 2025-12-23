#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
服务工厂，用于注册和管理所有服务
"""

from .dependency_injection.container import container
from .excel.base_excel_handler import BaseExcelHandler
from .excel.duplicate_result_excel_handler import DuplicateResultExcelHandler
from .excel.consistency_result_excel_handler import ConsistencyResultExcelHandler
from .excel.quality_result_excel_handler import QualityResultExcelHandler
from .quality.quality_checker import QualityChecker
from .keyword.keyword_matcher import KeywordMatcher
from .keyword.keyword_loader import KeywordLoader

class ServiceFactory:
    """
    服务工厂，用于注册和管理所有服务
    """
    
    @staticmethod
    def initialize():
        """
        初始化服务工厂，注册所有服务
        """
        # 注册Excel处理服务
        container.register(
            'base_excel_handler', 
            BaseExcelHandler,
            is_singleton=True
        )
        
        container.register(
            'duplicate_result_excel_handler', 
            DuplicateResultExcelHandler,
            is_singleton=True
        )
        
        container.register(
            'consistency_result_excel_handler', 
            ConsistencyResultExcelHandler,
            is_singleton=True
        )
        
        container.register(
            'quality_result_excel_handler', 
            QualityResultExcelHandler,
            is_singleton=True
        )
        
        # 注册关键词服务
        container.register(
            'keyword_matcher', 
            KeywordMatcher,
            is_singleton=True
        )
        
        container.register(
            'keyword_loader', 
            KeywordLoader,
            is_singleton=True
        )
        
        # 注册质量检核服务
        container.register(
            'quality_checker', 
            QualityChecker,
            is_singleton=True
        )
        
    @staticmethod
    def get_service(service_name: str):
        """
        获取服务实例
        
        Args:
            service_name: 服务名称
            
        Returns:
            服务实例
        """
        return container.resolve(service_name)
    
    @staticmethod
    def get_all_service_names():
        """
        获取所有注册的服务名称
        
        Returns:
            服务名称列表
        """
        return container.get_service_names()
    
    @staticmethod
    def register_service(service_name: str, service_cls, is_singleton: bool = True, **kwargs):
        """
        注册服务
        
        Args:
            service_name: 服务名称
            service_cls: 服务类
            is_singleton: 是否为单例模式
            **kwargs: 服务初始化参数
        """
        container.register(service_name, service_cls, is_singleton, **kwargs)