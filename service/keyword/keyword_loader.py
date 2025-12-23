#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
关键词加载器，负责从配置文件中加载关键词库
"""

import yaml
import os
from typing import Dict, List, Optional
from ..utils import FileUtils, logger, ErrorHandler

class KeywordLoader:
    """
    关键词加载器，负责从配置文件中加载关键词库
    """
    
    def __init__(self):
        """
        初始化关键词加载器
        """
        self.name = "KeywordLoader"
        self.default_keywords_path = os.path.join(
            FileUtils.get_project_root(),
            'config', 'ai_keywords.yaml'
        )
    
    def get_name(self) -> str:
        """
        获取服务名称
        
        Returns:
            服务名称
        """
        return self.name
    
    @ErrorHandler.handle_exception
    def load_keywords(self, custom_keywords_path: Optional[str] = None) -> Dict:
        """
        加载关键词库，优先使用自定义关键词库，其次使用默认关键词库
        如果两个都存在，将合并关键词
        
        Args:
            custom_keywords_path: 自定义关键词库路径
            
        Returns:
            加载的关键词字典
        """
        # 加载默认关键词库
        default_keywords = self.read_keywords_file(self.default_keywords_path)
        
        # 加载自定义关键词库
        custom_keywords = {}
        if custom_keywords_path and os.path.exists(custom_keywords_path):
            custom_keywords = self.read_keywords_file(custom_keywords_path)
        
        # 合并关键词
        merged_keywords = self._merge_keywords(default_keywords, custom_keywords)
        
        return merged_keywords
    
    @ErrorHandler.handle_exception
    def read_keywords_file(self, file_path: str) -> Dict:
        """
        读取关键词库文件
        
        Args:
            file_path: 关键词库文件路径
            
        Returns:
            关键词库字典
        """
        if not os.path.exists(file_path):
            logger.warning(f"关键词库文件不存在: {file_path}")
            return {}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict) and 'ai_positions' in data:
                    return data['ai_positions']
                return {}
        except Exception as e:
            logger.error(f"读取关键词库文件失败: {file_path}, 错误: {e}")
            return {}
    
    def _merge_keywords(self, default_keywords: Dict, custom_keywords: Dict) -> Dict:
        """
        合并关键词库
        
        Args:
            default_keywords: 默认关键词库
            custom_keywords: 自定义关键词库
            
        Returns:
            合并后的关键词库
        """
        merged = {}
        
        # 先添加默认关键词
        for position, words in default_keywords.items():
            if position not in merged:
                merged[position] = {}
            if isinstance(words, dict):
                merged[position].update(words)
            else:  # 列表格式，默认权重为1.0
                for word in words:
                    merged[position][word] = 1.0
        
        # 再添加自定义关键词，覆盖默认关键词
        for position, words in custom_keywords.items():
            if position not in merged:
                merged[position] = {}
            if isinstance(words, dict):
                merged[position].update(words)  # 自定义关键词会覆盖默认关键词的权重
            else:  # 列表格式，默认权重为1.0
                for word in words:
                    merged[position][word] = 1.0
        
        return merged