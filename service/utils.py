#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
公共工具类，包含项目中可复用的工具函数
"""

import re
import yaml
import os
import logging
from typing import List, Tuple, Any, Dict

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('interview_scan.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class TextUtils:
    """
    文本处理工具类
    """
    
    @staticmethod
    def highlight_negative_keywords(text: str, negative_keywords_str: str) -> str:
        """
        标红负向关键词
        
        Args:
            text: 原始文本
            negative_keywords_str: 负向关键词字符串，以'、'分隔
            
        Returns:
            标红负向关键词后的HTML文本
        """
        if not text or not negative_keywords_str:
            return text
        
        # 将负向关键词字符串转换为列表
        negative_keywords = [kw.strip() for kw in negative_keywords_str.split('、') if kw.strip()]
        if not negative_keywords:
            return text
        
        # 按长度排序，优先匹配长关键词
        negative_keywords = sorted(negative_keywords, key=len, reverse=True)
        used = set()
        result = []
        current_pos = 0
        
        # 遍历文本，标红匹配的关键词
        while current_pos < len(text):
            match = None
            match_len = 0
            
            # 查找匹配的关键词
            for kw in negative_keywords:
                if kw and kw not in used and text[current_pos:current_pos+len(kw)] == kw:
                    match = kw
                    match_len = len(kw)
                    break
            
            if match:
                # 添加匹配前的文本
                if current_pos > 0:
                    result.append(text[:current_pos])
                
                # 标红匹配的关键词
                result.append(f"<span style='color:red'>{match}</span>")
                used.add(match)
                
                # 更新当前位置
                text = text[current_pos+match_len:]
                current_pos = 0
            else:
                current_pos += 1
        
        # 添加剩余文本
        result.append(text)
        return ''.join(result)
    
    @staticmethod
    def find_all_common_substrings(s1: str, s2: str, min_len: int = 2) -> List[str]:
        """
        查找两个字符串的所有公共子串
        
        Args:
            s1: 第一个字符串
            s2: 第二个字符串
            min_len: 最小公共子串长度
            
        Returns:
            公共子串列表
        """
        commons = set()
        m, n = len(s1), len(s2)
        dp = [[0]*(n+1) for _ in range(m+1)]
        
        for i in range(m):
            for j in range(n):
                if s1[i] == s2[j]:
                    dp[i+1][j+1] = dp[i][j]+1
                    if dp[i+1][j+1] >= min_len:
                        commons.add(s1[i-dp[i+1][j+1]+1:i+1])
        
        commons = list(commons)
        commons.sort(key=len, reverse=True)
        
        # 过滤掉包含在其他公共子串中的子串
        filtered = []
        for c in commons:
            if not any(c in f and c != f for f in filtered):
                filtered.append(c)
        
        return filtered
    
    @staticmethod
    def parse_percent(val: Any) -> int:
        """
        解析百分比字符串为整数
        
        Args:
            val: 百分比值，可以是字符串或数字
            
        Returns:
            百分比对应的整数
        """
        try:
            return int(str(val).replace('%', ''))
        except Exception:
            return 0

class FileUtils:
    """
    文件处理工具类
    """
    
    @staticmethod
    def read_yaml_file(file_path: str) -> Dict:
        """
        读取YAML文件
        
        Args:
            file_path: YAML文件路径
            
        Returns:
            YAML文件内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            logger.warning(f"文件不存在: {file_path}")
            return {}
        except yaml.YAMLError as e:
            logger.error(f"YAML文件格式错误: {file_path}, 错误: {e}")
            return {}
        except Exception as e:
            logger.error(f"读取文件失败: {file_path}, 错误: {e}")
            return {}
    
    @staticmethod
    def write_yaml_file(file_path: str, data: Dict) -> bool:
        """
        写入YAML文件
        
        Args:
            file_path: YAML文件路径
            data: 要写入的数据
            
        Returns:
            是否写入成功
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
            return True
        except Exception as e:
            logger.error(f"写入YAML文件失败: {file_path}, 错误: {e}")
            return False
    
    @staticmethod
    def get_project_root() -> str:
        """
        获取项目根目录
        
        Returns:
            项目根目录路径
        """
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class ErrorHandler:
    """
    错误处理工具类
    """
    
    @staticmethod
    def handle_exception(func):
        """
        异常处理装饰器
        
        Args:
            func: 要装饰的函数
            
        Returns:
            装饰后的函数
        """
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"执行函数 {func.__name__} 时出错: {e}")
                raise
        return wrapper
    
    @staticmethod
    def safe_execute(func, default=None, *args, **kwargs):
        """
        安全执行函数，捕获所有异常
        
        Args:
            func: 要执行的函数
            default: 异常时返回的默认值
            *args: 函数参数
            **kwargs: 函数关键字参数
            
        Returns:
            函数执行结果或默认值
        """
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"安全执行函数时出错: {e}")
            return default
