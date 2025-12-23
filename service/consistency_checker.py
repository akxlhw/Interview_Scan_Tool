#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import yaml
import os
import pandas as pd
from typing import List, Dict, Tuple, Optional
from .config_manager import ConfigManager
from textblob import TextBlob

class ConsistencyChecker:
    """
    面试意见一致性检查器，用于检查面试意见评价与结论是否一致
    """
    
    def __init__(self, negative_keywords_path: str = None):
        """
        初始化一致性检查器
        
        Args:
            negative_keywords_path: 自定义负向关键词库路径
        """
        self.config_manager = ConfigManager()
        self.negative_keywords = []
        self.negation_words = []
        self.positive_follow_words = []
        
        # 配置路径
        self.DEFAULT_NEGATIVE_KEYWORDS_PATH = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'config', 'ai_neg_keywords.yaml'
        )
        
        self.negative_keywords_path = negative_keywords_path or self.DEFAULT_NEGATIVE_KEYWORDS_PATH
        
        # 加载关键词库
        self._load_keywords()
        
        # 获取数据列配置
        self.data_columns = self.config_manager.get_data_columns()
    
    def _load_keywords(self):
        """
        加载所有关键词库：负向关键词、否定词、正向词
        """
        try:
            with open(self.negative_keywords_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}
                self.negative_keywords = config.get('negative_keywords', [])
                # 加载否定词，如无配置则使用默认值
                self.negation_words = config.get('negation_words', [
                    '不', '没有', '非', '无', '未', '不是', '不会', '不能', '不要', '不用'
                ])
                # 加载正向词后缀，如无配置则使用默认值
                self.positive_follow_words = config.get('positive_follow_words', [
                    '出色', '优秀', '良好', '不错', '可以', '还行', '合格', '通过', '进步', '提升'
                ])
        except FileNotFoundError:
            # 默认关键词配置
            default_config = {
                'negative_keywords': [
                    "缺乏", "不足", "薄弱", "欠缺", "较差", "不够",
                    "不熟悉", "不了解", "不掌握", "经验不足", "能力有限",
                    "基础薄弱", "逻辑混乱", "表达不清", "反应迟钝",
                    "学习能力差", "沟通能力弱", "团队协作差", "主动性不够",
                    "责任心不强", "抗压能力弱", "专业知识不足", "技术能力欠缺"
                ],
                'negation_words': ['不', '没有', '非', '无', '未', '不是', '不会', '不能', '不要', '不用'],
                'positive_follow_words': ['出色', '优秀', '良好', '不错', '可以', '还行', '合格', '通过', '进步', '提升']
            }
            # 保存默认配置到文件
            self.save_keywords(default_config)
            # 加载默认配置
            self.negative_keywords = default_config['negative_keywords']
            self.negation_words = default_config['negation_words']
            self.positive_follow_words = default_config['positive_follow_words']
        except Exception as e:
            print(f"加载关键词库失败: {e}")
            # 使用默认配置
            self.negative_keywords = []
            self.negation_words = ['不', '没有', '非', '无', '未', '不是', '不会', '不能', '不要', '不用']
            self.positive_follow_words = ['出色', '优秀', '良好', '不错', '可以', '还行', '合格', '通过', '进步', '提升']
    
    def save_keywords(self, keywords_config: Dict):
        """
        保存所有关键词配置
        
        Args:
            keywords_config: 包含所有关键词配置的字典
        """
        try:
            with open(self.negative_keywords_path, 'w', encoding='utf-8') as f:
                yaml.dump(keywords_config, f, default_flow_style=False, allow_unicode=True)
            
            # 更新内存中的关键词
            self.negative_keywords = keywords_config.get('negative_keywords', self.negative_keywords)
            self.negation_words = keywords_config.get('negation_words', self.negation_words)
            self.positive_follow_words = keywords_config.get('positive_follow_words', self.positive_follow_words)
            return True
        except Exception as e:
            print(f"保存关键词库失败: {e}")
            return False
    
    def save_negative_keywords(self, keywords: List[str]):
        """
        保存负向关键词库
        
        Args:
            keywords: 负向关键词列表
        """
        keywords_config = {
            'negative_keywords': keywords,
            'negation_words': self.negation_words,
            'positive_follow_words': self.positive_follow_words
        }
        return self.save_keywords(keywords_config)
    
    def save_negation_words(self, negation_words: List[str]):
        """
        保存否定词库
        
        Args:
            negation_words: 否定词列表
        """
        keywords_config = {
            'negative_keywords': self.negative_keywords,
            'negation_words': negation_words,
            'positive_follow_words': self.positive_follow_words
        }
        result = self.save_keywords(keywords_config)
        if result:
            self.negation_words = negation_words
        return result
    
    def save_positive_follow_words(self, positive_follow_words: List[str]):
        """
        保存正向词后缀库
        
        Args:
            positive_follow_words: 正向词后缀列表
        """
        keywords_config = {
            'negative_keywords': self.negative_keywords,
            'negation_words': self.negation_words,
            'positive_follow_words': positive_follow_words
        }
        result = self.save_keywords(keywords_config)
        if result:
            self.positive_follow_words = positive_follow_words
        return result
    
    def get_negation_words(self) -> List[str]:
        """
        获取当前否定词列表
        
        Returns:
            否定词列表
        """
        return self.negation_words
    
    def get_positive_follow_words(self) -> List[str]:
        """
        获取当前正向词后缀列表
        
        Returns:
            正向词后缀列表
        """
        return self.positive_follow_words
    
    def get_negative_keywords(self) -> List[str]:
        """
        获取当前负向关键词列表
        
        Returns:
            负向关键词列表
        """
        return self.negative_keywords.copy()
    
    def _check_negative_content(self, content: str) -> Tuple[bool, List[str]]:
        """
        检查内容中是否包含负向关键词，考虑上下文语境
        
        Args:
            content: 要检查的内容
            
        Returns:
            (是否包含负向关键词, 匹配到的负向关键词列表)
        """
        if not content or not self.negative_keywords:
            return False, []
        
        matched_keywords = []
        
        # 遍历所有负向关键词
        for keyword in self.negative_keywords:
            # 找到关键词在文本中所有出现的位置
            keyword_lower = keyword.lower()
            content_lower = content.lower()
            start_pos = 0
            
            while start_pos < len(content):
                pos = content_lower.find(keyword_lower, start_pos)
                if pos == -1:
                    break
                
                # 检查关键词前面是否有否定词（考虑前5个字符内）
                has_negation = False
                check_start = max(0, pos - 5)
                prefix = content[check_start:pos]
                for neg_word in self.negation_words:
                    if neg_word in prefix:
                        has_negation = True
                        break
                
                # 检查关键词后面是否有正向词（考虑后20个字符内）
                has_positive_follow = False
                check_end = min(len(content), pos + len(keyword) + 20)
                suffix = content[pos + len(keyword):check_end]
                for pos_word in self.positive_follow_words:
                    if pos_word in suffix:
                        has_positive_follow = True
                        break
                
                # 如果没有否定词前缀且没有正向词后缀，则认为是真正的负向关键词
                if not has_negation and not has_positive_follow:
                    if keyword not in matched_keywords:
                        matched_keywords.append(keyword)
                
                # 继续查找下一个匹配位置
                start_pos = pos + len(keyword)
        
        return len(matched_keywords) > 0, matched_keywords
    
    def _analyze_sentiment(self, content: str) -> float:
        """
        分析文本情感倾向，返回情感分数
        
        Args:
            content: 要分析的文本
            
        Returns:
            情感分数，范围[-1.0, 1.0]，分数越低表示越负面
        """
        if not content:
            return 0.0
        
        try:
            # 使用TextBlob进行情感分析
            blob = TextBlob(content)
            return blob.sentiment.polarity
        except Exception as e:
            print(f"情感分析失败: {e}")
            return 0.0
    
    def _is_negatively_semantic(self, content: str) -> bool:
        """
        基于语义分析判断文本是否为负向评价，考虑上下文语境
        
        Args:
            content: 要分析的文本
            
        Returns:
            是否为负向评价
        """
        if not content:
            return False
        
        # 1. 进行情感分析
        sentiment_score = self._analyze_sentiment(content)
        
        # 2. 检查负向关键词，并考虑上下文语境
        has_negative_keywords, matched_keywords = self._check_negative_content(content)
        
        # 如果没有匹配到负向关键词，直接基于情感分数判断
        if not has_negative_keywords:
            return sentiment_score < -0.2
        
        # 3. 上下文语境分析，处理可能的误报情况
        
        # 3.2 检查每个匹配的关键词的上下文
        is_actually_negative = False
        
        for keyword in matched_keywords:
            # 找到关键词在文本中的位置
            keyword_pos = content.find(keyword)
            if keyword_pos == -1:
                continue
            
            # 检查关键词前面是否有否定词（考虑前5个字符内）
            has_negation = False
            start_pos = max(0, keyword_pos - 5)
            prefix = content[start_pos:keyword_pos]
            for neg_word in self.negation_words:
                if neg_word in prefix:
                    has_negation = True
                    break
            
            # 检查关键词后面是否有正向词（考虑后20个字符内）
            has_positive_follow = False
            end_pos = min(len(content), keyword_pos + len(keyword) + 20)
            suffix = content[keyword_pos + len(keyword):end_pos]
            for pos_word in self.positive_follow_words:
                if pos_word in suffix:
                    has_positive_follow = True
                    break
            
            # 如果没有否定词前缀且没有正向词后缀，则认为是真正的负向关键词
            if not has_negation and not has_positive_follow:
                is_actually_negative = True
                break
        
        # 4. 综合判断：
        # - 如果存在真正的负向关键词，或者
        # - 情感分数非常低（<-0.3），则判断为负向评价
        return is_actually_negative or sentiment_score < -0.3
    
    def check_consistency(self, interview_data: pd.DataFrame) -> pd.DataFrame:
        """
        检查面试意见一致性
        
        Args:
            interview_data: 面试数据，包含三轮面试的评价和结论
            
        Returns:
            包含一致性检查结果的数据框
        """
        # 获取面试意见与结论的映射关系
        opinion_conclusion_map = self.data_columns.get('opinion_conclusion_map', {})
        
        # 创建结果数据框
        result_df = interview_data.copy()
        
        # 为所有候选人执行一致性检查
        for opinion_col, conclusion_col in opinion_conclusion_map.items():
            # 提取面试轮次名称（如"专业面试1"）
            interview_round = opinion_col.split('-')[0]
            
            # 检查列是否存在
            if opinion_col not in result_df.columns or conclusion_col not in result_df.columns:
                continue
            
            # 获取一致性检查结果列名
            consistency_col = f'{interview_round}-一致性检查结果'
            evaluation_col = f'{interview_round}-一致性评价'
            negative_keywords_col = f'{interview_round}-负向关键词'
            negative_keywords_count_col = f'{interview_round}-负向关键词个数'
            
            # 为结果DataFrame添加这些列
            result_df[consistency_col] = '合格'  # 默认值设为合格
            result_df[evaluation_col] = '评价与结论一致'  # 默认评价
            result_df[negative_keywords_col] = ''  # 默认无负向关键词
            result_df[negative_keywords_count_col] = 0  # 默认负向关键词个数为0
            
            # 遍历所有候选人，执行一致性检查
            for index, row in result_df.iterrows():
                # 执行一致性检查
                opinion = str(row[opinion_col]) if pd.notna(row[opinion_col]) else ''
                conclusion = str(row[conclusion_col]) if pd.notna(row[conclusion_col]) else ''
                
                # 检查是否包含负向关键词
                has_negative_keywords, matched_keywords = self._check_negative_content(opinion)
                
                # 基于语义分析判断是否为负向评价
                is_negatively_semantic = self._is_negatively_semantic(opinion)
                
                # 检查结论类型
                is_conclusion_excellent = False
                if conclusion:
                    conclusion_lower = conclusion.strip().lower()
                    conclusion_upper = conclusion.strip().upper()
                    # 判断结论类型
                    if conclusion_upper in ['A', 'A-'] or '优秀' in conclusion_lower:
                        is_conclusion_excellent = True
                
                # 综合判断是否为负向评价
                has_negative = has_negative_keywords or is_negatively_semantic
                negative_keywords_count = len(matched_keywords)
                
                # 简化后的一致性检查逻辑：只保留一条规则
                # 规则：存在负向评价且结论为优秀时判定为不合格，其余情况均为合格
                if has_negative and is_conclusion_excellent:
                    # 有负向评价但结论为优秀，标记为不合格
                    result_df.at[index, consistency_col] = '不合格'
                    result_df.at[index, evaluation_col] = f'存在负向评价但结论为优秀({conclusion})，负向关键词：{"、".join(matched_keywords)}'
                    result_df.at[index, negative_keywords_col] = "、".join(matched_keywords)
                    result_df.at[index, f'{interview_round}-负向关键词个数'] = negative_keywords_count
                else:
                    # 其余所有情况均为合格
                    result_df.at[index, consistency_col] = '合格'
                    result_df.at[index, evaluation_col] = '评价与结论一致'
                    result_df.at[index, negative_keywords_col] = ''
                    result_df.at[index, f'{interview_round}-负向关键词个数'] = negative_keywords_count
        
        return result_df
    
    def run_check(self, data: pd.DataFrame) -> Dict:
        """
        运行一致性检查
        
        Args:
            data: 输入数据
            
        Returns:
            检查结果，包含：
            - result_df: 包含一致性检查结果的数据框
            - summary: 检查摘要信息
        """
        try:
            # 执行一致性检查
            result_df = self.check_consistency(data)
            
            # 生成摘要信息
            summary = {}
            opinion_conclusion_map = self.data_columns.get('opinion_conclusion_map', {})
            
            # 收集所有一致性检查结果列
            consistency_columns = [col for col in result_df.columns if '一致性检查结果' in col]
            
            for col in consistency_columns:
                interview_round = col.split('-')[0]
                total = len(result_df)
                inconsistent = len(result_df[result_df[col] == '不合格'])
                summary[interview_round] = {
                    'total': total,
                    'inconsistent': inconsistent,
                    'consistent': total - inconsistent
                }
            
            # 整体摘要
            overall_total = len(result_df)
            overall_inconsistent = 0
            for col in consistency_columns:
                overall_inconsistent += len(result_df[result_df[col] == '不合格'])
            
            summary['overall'] = {
                'total': overall_total,
                'inconsistent': overall_inconsistent,
                'consistent': overall_total * len(consistency_columns) - overall_inconsistent,
                'check_rounds': len(consistency_columns)
            }
            
            return {
                'result_df': result_df,
                'summary': summary,
                'success': True
            }
        except Exception as e:
            print(f"一致性检查失败: {e}")
            return {
                'result_df': None,
                'summary': {},
                'success': False,
                'error': str(e)
            }
