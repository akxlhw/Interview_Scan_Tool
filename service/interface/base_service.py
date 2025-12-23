#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
服务层接口基类
"""

from abc import ABC, abstractmethod

class BaseService(ABC):
    """
    所有服务的基类
    """
    
    @abstractmethod
    def initialize(self):
        """
        初始化服务
        """
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """
        获取服务名称
        
        Returns:
            服务名称
        """
        pass