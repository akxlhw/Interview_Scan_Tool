#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
依赖注入容器
"""

import logging
from typing import Dict, Type, Any, Optional
from ..interface.base_service import BaseService

logger = logging.getLogger(__name__)

class Container:
    """
    简单的依赖注入容器，用于管理服务的注册和解析
    """
    
    def __init__(self):
        """
        初始化依赖注入容器
        """
        self._services: Dict[str, Dict[str, Any]] = {}
        self._instances: Dict[str, Any] = {}
    
    def register(self, 
                 service_name: str, 
                 service_cls: Type, 
                 is_singleton: bool = True, 
                 **kwargs):
        """
        注册服务
        
        Args:
            service_name: 服务名称
            service_cls: 服务类
            is_singleton: 是否为单例模式
            **kwargs: 服务初始化参数
        """
        self._services[service_name] = {
            'cls': service_cls,
            'is_singleton': is_singleton,
            'kwargs': kwargs
        }
        logger.info(f"服务已注册: {service_name}, 类型: {service_cls.__name__}, 单例: {is_singleton}")
    
    def resolve(self, service_name: str) -> Optional[Any]:
        """
        解析服务实例
        
        Args:
            service_name: 服务名称
            
        Returns:
            服务实例，如不存在则返回None
        """
        if service_name not in self._services:
            logger.error(f"服务未注册: {service_name}")
            return None
        
        # 如果是单例模式且已存在实例，直接返回
        if service_name in self._instances and self._services[service_name]['is_singleton']:
            return self._instances[service_name]
        
        # 创建新实例
        service_info = self._services[service_name]
        service_cls = service_info['cls']
        kwargs = service_info['kwargs']
        
        try:
            instance = service_cls(**kwargs)
            logger.info(f"服务实例已创建: {service_name}, 类型: {service_cls.__name__}")
            
            # 如果是单例模式，保存实例
            if service_info['is_singleton']:
                self._instances[service_name] = instance
            
            return instance
        except Exception as e:
            logger.error(f"创建服务实例失败: {service_name}, 错误: {e}")
            return None
    
    def get_service_names(self) -> list:
        """
        获取所有注册的服务名称
        
        Returns:
            服务名称列表
        """
        return list(self._services.keys())
    
    def unregister(self, service_name: str):
        """
        注销服务
        
        Args:
            service_name: 服务名称
        """
        if service_name in self._services:
            del self._services[service_name]
            if service_name in self._instances:
                del self._instances[service_name]
            logger.info(f"服务已注销: {service_name}")
    
    def clear(self):
        """
        清空所有服务和实例
        """
        self._services.clear()
        self._instances.clear()
        logger.info("所有服务和实例已清空")

# 创建全局容器实例
container = Container()