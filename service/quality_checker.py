import re
import yaml
import os
import concurrent.futures
import time
from datetime import datetime
from typing import Dict, List, Set, Optional, Tuple
import pandas as pd
from models.embedding_base import get_embedding_model
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from .config_manager import ConfigManager

class QualityChecker:
    """
    面试意见质量检核器，用于检查面试意见是否包含对候选人项目经验的显性评价
    支持自定义关键词库和默认内置AI词库
    """
    
    # 默认关键词库路径
    DEFAULT_KEYWORDS_PATH = os.path.join("config", "ai_keywords.yaml")
    
    def __init__(self, custom_keywords_path: str = None):
        """
        初始化质量检核器
        
        Args:
            custom_keywords_path: 自定义关键词库路径
        """
        self.custom_keywords_path = custom_keywords_path
        self.keywords = {}
        self.strong_related_keywords = []  # 强相关具体关键词（权重1.0）
        self.weak_related_keywords = []    # 弱相关笼统关键词（权重0.5）
        self.embedding_model = None
        
        # 使用ConfigManager获取配置
        self.config_manager = ConfigManager()
        
        # 配置路径
        self.DEFAULT_KEYWORDS_PATH = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'config', 'ai_keywords.yaml'
        )
        
        # 加载配置
        self.quality_checker_config = self.config_manager.get('quality_checker', default={}, deep=True)
        
        # 加载关键词库
        self._load_keywords()
    
    def _load_keywords(self):
        """
        加载关键词库，优先使用自定义关键词库，其次使用默认关键词库
        如果两个都存在，将合并关键词
        同时根据权重分类强相关和弱相关关键词
        """
        # 加载默认关键词库
        default_keywords = self._read_keywords_file(self.DEFAULT_KEYWORDS_PATH)
        
        # 加载自定义关键词库
        custom_keywords = {}
        if self.custom_keywords_path and os.path.exists(self.custom_keywords_path):
            custom_keywords = self._read_keywords_file(self.custom_keywords_path)
        
        # 处理默认关键词库 - 适配ai_positions格式
        if 'ai_positions' in default_keywords:
            for position, words in default_keywords['ai_positions'].items():
                if position not in self.keywords:
                    self.keywords[position] = {}
                if isinstance(words, dict):
                    self.keywords[position].update(words)
        else:
            # 兼容旧格式
            for position, words in default_keywords.items():
                if position not in self.keywords:
                    self.keywords[position] = {}
                if isinstance(words, dict):
                    self.keywords[position].update(words)
                else:  # 列表格式，默认权重为1.0
                    for word in words:
                        self.keywords[position][word] = 1.0
        
        # 处理自定义关键词库
        if 'ai_positions' in custom_keywords:
            for position, words in custom_keywords['ai_positions'].items():
                if position not in self.keywords:
                    self.keywords[position] = {}
                if isinstance(words, dict):
                    self.keywords[position].update(words)  # 自定义关键词会覆盖默认关键词
        else:
            # 兼容旧格式
            for position, words in custom_keywords.items():
                if position not in self.keywords:
                    self.keywords[position] = {}
                if isinstance(words, dict):
                    self.keywords[position].update(words)
                else:
                    for word in words:
                        self.keywords[position][word] = 1.0
        
        # 根据权重分类强相关和弱相关关键词
        # 强相关关键词：权重为1.0的关键词（技术细节、具体术语）
        # 弱相关关键词：权重为0.5的关键词（笼统描述、通用评价）
        self.strong_related_keywords = []
        self.weak_related_keywords = []
        
        # 从所有关键词中提取分类
        for position, words in self.keywords.items():
            for word, weight in words.items():
                if weight == 1.0 and word not in self.strong_related_keywords:
                    self.strong_related_keywords.append(word)
                elif weight == 0.5 and word not in self.weak_related_keywords:
                    self.weak_related_keywords.append(word)
    
    def _read_keywords_file(self, file_path: str) -> Dict:
        """
        读取关键词库文件
        
        Args:
            file_path: 关键词库文件路径
            
        Returns:
            关键词库字典，支持嵌套结构
        """
        if not os.path.exists(file_path):
            return {}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict) and 'ai_positions' in data:
                    return data['ai_positions']
                return {}
        except Exception as e:
            print(f"读取关键词库文件失败: {e}")
            return {}
    
    def _load_config(self) -> Dict:
        """
        加载配置文件
        
        Returns:
            配置字典
        """
        if not os.path.exists(self.CONFIG_PATH):
            return {}
        
        try:
            with open(self.CONFIG_PATH, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            print(f"读取配置文件失败: {e}")
            # 返回默认配置
            return {
                'quality_checker': {
                    'keyword_threshold': 0.2,
                    'semantic_threshold': 0.7,
                    'vague_threshold': 20,
                    'keyword_weight': 0.6,
                    'semantic_weight': 0.4
                }
            }
    
    def initialize_embedding_model(self):
        """
        初始化嵌入模型，用于语义相似度计算
        """
        if self.embedding_model is None:
            try:
                self.embedding_model = get_embedding_model()
            except Exception as e:
                print(f"初始化嵌入模型失败: {e}")
                self.embedding_model = None
    
    def _process_single_opinion(self, idx, row, opinion_column, all_keywords, use_semantic, embedding_model_available):
        """
        处理单条面试意见
        
        Args:
            idx: 数据索引
            row: 数据行
            opinion_column: 面试意见列名
            all_keywords: 所有关键词
            use_semantic: 是否使用语义相似度
            embedding_model_available: 嵌入模型是否可用
            
        Returns:
            处理结果字典
        """
        opinion = str(row.get(opinion_column, "")).strip()
        
        if not opinion:
            return {
                'idx': idx,
                '质量检核结果': "不合格",
                '评价': "面试意见为空",
                '关键词匹配': "",
                '强相关关键词匹配': "",
                '负向关键词': ""
            }
        
        # 关键词匹配检查
        keyword_matches, match_count, weighted_score = self._check_keyword_matches(opinion, all_keywords)
        
        # 计算强相关关键词匹配数量
        strong_matches = [kw for kw in self.strong_related_keywords if self._keyword_match(opinion, kw)]
        strong_match_count = len(strong_matches)
        
        # 检查是否满足合格标准
        # 标准1: 面试意见字数在60字以上
        meet_length_standard = len(opinion) >= 60
        
        # 标准2: 至少有2个强相关关键词匹配
        meet_strong_keyword_standard = strong_match_count >= 2
        
        # 判断最终质量结果
        quality_result = "不合格"
        evaluation = ""
        
        # 根据新标准判断
        if not meet_length_standard:
            evaluation = f"面试意见字数不足60字，当前字数为{len(opinion)}字"
        elif not meet_strong_keyword_standard:
            evaluation = f"强相关关键词匹配数量不足2个，当前匹配{strong_match_count}个"
        else:
            quality_result = "合格"
            evaluation = f"满足所有合格标准：字数{len(opinion)}字，匹配{strong_match_count}个强相关关键词"
        
        # 检测负向关键词
        # 加载负向关键词
        negative_keywords_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'config', 'ai_neg_keywords.yaml'
        )
        try:
            with open(negative_keywords_path, 'r', encoding='utf-8') as f:
                import yaml
                config = yaml.safe_load(f) or {}
                negative_keywords = config.get('negative_keywords', [])
                negation_words = config.get('negation_words', [
                    '不', '没有', '非', '无', '未', '不是', '不会', '不能', '不要', '不用'
                ])
                positive_follow_words = config.get('positive_follow_words', [
                    '出色', '优秀', '良好', '不错', '可以', '还行', '合格', '通过', '进步', '提升'
                ])
        except Exception as e:
            print(f"加载负向关键词失败: {e}")
            negative_keywords = []
            negation_words = []
            positive_follow_words = []
        
        # 检测负向关键词
        matched_negative_keywords = []
        for keyword in negative_keywords:
            keyword_lower = keyword.lower()
            content_lower = opinion.lower()
            start_pos = 0
            
            while start_pos < len(opinion):
                pos = content_lower.find(keyword_lower, start_pos)
                if pos == -1:
                    break
                
                # 检查关键词前面是否有否定词（考虑前5个字符内）
                has_negation = False
                check_start = max(0, pos - 5)
                prefix = opinion[check_start:pos]
                for neg_word in negation_words:
                    if neg_word in prefix:
                        has_negation = True
                        break
                
                # 检查关键词后面是否有正向词（考虑后20个字符内）
                has_positive_follow = False
                check_end = min(len(opinion), pos + len(keyword) + 20)
                suffix = opinion[pos + len(keyword):check_end]
                for pos_word in positive_follow_words:
                    if pos_word in suffix:
                        has_positive_follow = True
                        break
                
                # 如果没有否定词前缀且没有正向词后缀，则认为是真正的负向关键词
                if not has_negation and not has_positive_follow:
                    if keyword not in matched_negative_keywords:
                        matched_negative_keywords.append(keyword)
                
                # 继续查找下一个匹配位置
                start_pos = pos + len(keyword)
        
        return {
            'idx': idx,
            '质量检核结果': quality_result,
            '评价': evaluation,
            '关键词匹配': ", ".join(keyword_matches[:10]),
            '强相关关键词匹配': ", ".join(strong_matches[:10]),
            '负向关键词': ", ".join(matched_negative_keywords),
            '负向关键词个数': len(matched_negative_keywords)
        }
    
    def check_quality(self, interview_opinions: pd.DataFrame, 
                     opinion_column: str = "面试意见",
                     position_type: str = "general",
                     use_semantic: bool = True,
                     keyword_threshold: float = None,
                     semantic_threshold: float = None,
                     parallel: bool = True,
                     max_workers: int = None,
                     show_progress: bool = True) -> pd.DataFrame:
        """
        检查面试意见质量
        
        Args:
            interview_opinions: 包含面试意见的DataFrame
            opinion_column: 面试意见所在列名
            position_type: 岗位类型，默认为general
            use_semantic: 是否使用语义相似度计算
            keyword_threshold: 关键词覆盖率阈值
            semantic_threshold: 语义相似度阈值
            parallel: 是否使用并行处理，默认为True
            max_workers: 并行工作线程数，默认为CPU核心数
            show_progress: 是否显示处理进度和预估时间，默认为True
            
        Returns:
            添加质量检核结果的DataFrame
        """
        # 复制输入数据，避免修改原数据
        result_df = interview_opinions.copy()
        
        # 初始化结果列
        result_df['质量检核结果'] = ""
        result_df['关键词匹配'] = ""
        result_df['评价'] = ""
        result_df['强相关关键词匹配'] = ""
        result_df['负向关键词'] = ""
        result_df['负向关键词个数'] = 0
        
        # 获取对应岗位的关键词
        position_keywords = self.keywords.get(position_type, {})
        general_keywords = self.keywords.get('general', {})
        
        # 合并岗位关键词和通用关键词
        all_keywords = {}
        all_keywords.update(general_keywords)
        all_keywords.update(position_keywords)  # 岗位特定关键词会覆盖通用关键词的权重
        
        # 初始化嵌入模型（如果启用语义计算）
        embedding_model_available = False
        if use_semantic:
            self.initialize_embedding_model()
            embedding_model_available = self.embedding_model is not None
        
        # 总记录数
        total_records = len(result_df)
        if total_records == 0:
            return result_df
        
        # 进度跟踪变量
        completed_count = 0
        start_time = time.time()
        last_progress_time = start_time
        
        # 确定是否使用并行处理
        if parallel and total_records > 1:
            # 确定线程池大小
            actual_max_workers = max_workers or min(32, os.cpu_count() or 4)
            if show_progress:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 开始质量检核：共 {total_records} 条记录，使用 {actual_max_workers} 线程")
            
            # 使用线程池并行处理
            with concurrent.futures.ThreadPoolExecutor(max_workers=actual_max_workers) as executor:
                # 提交所有任务
                future_to_idx = {executor.submit(
                    self._process_single_opinion,
                    idx, row, opinion_column, all_keywords, use_semantic, embedding_model_available
                ): idx for idx, row in result_df.iterrows()}
                
                # 收集结果
                for future in concurrent.futures.as_completed(future_to_idx):
                    try:
                        result = future.result()
                        idx = result['idx']
                        result_df.at[idx, '质量检核结果'] = result['质量检核结果']
                        result_df.at[idx, '评价'] = result['评价']
                        result_df.at[idx, '关键词匹配'] = result['关键词匹配']
                        result_df.at[idx, '强相关关键词匹配'] = result['强相关关键词匹配']
                        result_df.at[idx, '负向关键词'] = result['负向关键词']
                        result_df.at[idx, '负向关键词个数'] = result['负向关键词个数']
                    except Exception as e:
                        idx = future_to_idx[future]
                        print(f"处理索引 {idx} 的面试意见时出错: {e}")
                        result_df.at[idx, '质量检核结果'] = "处理出错"
                        result_df.at[idx, '评价'] = f"处理过程中出现错误: {str(e)}"
                    finally:
                        completed_count += 1
                        
                        # 显示进度和预估时间
                        if show_progress:
                            current_time = time.time()
                            # 每处理10条或每1秒更新一次进度
                            if completed_count % 10 == 0 or (current_time - last_progress_time >= 1.0):
                                elapsed_time = current_time - start_time
                                progress_percent = (completed_count / total_records) * 100
                                
                                # 计算预估剩余时间
                                if completed_count > 0:
                                    records_per_second = completed_count / elapsed_time if elapsed_time > 0 else 0
                                    remaining_records = total_records - completed_count
                                    estimated_remaining = remaining_records / records_per_second if records_per_second > 0 else 0
                                    
                                    # 格式化时间显示
                                    elapsed_str = self._format_time(elapsed_time)
                                    remaining_str = self._format_time(estimated_remaining)
                                    
                                    print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                                          f"进度: {completed_count}/{total_records} ({progress_percent:.1f}%) | "
                                          f"已用时间: {elapsed_str} | "
                                          f"预估剩余: {remaining_str} | "
                                          f"速度: {records_per_second:.1f} 条/秒")
                                    last_progress_time = current_time
        else:
            # 串行处理（对于少量数据或禁用并行的情况）
            if show_progress:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 开始质量检核：共 {total_records} 条记录，使用串行处理")
                
            for idx, row in result_df.iterrows():
                try:
                    result = self._process_single_opinion(
                        idx, row, opinion_column, all_keywords, use_semantic, embedding_model_available
                    )
                    result_df.at[idx, '质量检核结果'] = result['质量检核结果']
                    result_df.at[idx, '评价'] = result['评价']
                    result_df.at[idx, '关键词匹配'] = result['关键词匹配']
                    result_df.at[idx, '强相关关键词匹配'] = result['强相关关键词匹配']
                    result_df.at[idx, '负向关键词'] = result['负向关键词']
                    result_df.at[idx, '负向关键词个数'] = result['负向关键词个数']
                except Exception as e:
                    print(f"处理索引 {idx} 的面试意见时出错: {e}")
                    result_df.at[idx, '质量检核结果'] = "处理出错"
                    result_df.at[idx, '评价'] = f"处理过程中出现错误: {str(e)}"
                finally:
                    completed_count += 1
                    
                    # 显示进度和预估时间
                    if show_progress:
                        current_time = time.time()
                        # 每处理10条或每1秒更新一次进度
                        if completed_count % 10 == 0 or (current_time - last_progress_time >= 1.0) or completed_count == total_records:
                            elapsed_time = current_time - start_time
                            progress_percent = (completed_count / total_records) * 100
                            
                            # 计算预估剩余时间
                            if completed_count > 0:
                                records_per_second = completed_count / elapsed_time if elapsed_time > 0 else 0
                                remaining_records = total_records - completed_count
                                estimated_remaining = remaining_records / records_per_second if records_per_second > 0 else 0
                                
                                # 格式化时间显示
                                elapsed_str = self._format_time(elapsed_time)
                                remaining_str = self._format_time(estimated_remaining)
                                
                                print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                                      f"进度: {completed_count}/{total_records} ({progress_percent:.1f}%) | "
                                      f"已用时间: {elapsed_str} | "
                                      f"预估剩余: {remaining_str} | "
                                      f"速度: {records_per_second:.1f} 条/秒")
                                last_progress_time = current_time
        
        # 显示完成信息
        if show_progress:
            total_time = time.time() - start_time
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 质量检核完成！总用时: {self._format_time(total_time)}")
        
        return result_df
        
    def _format_time(self, seconds: float) -> str:
        """
        格式化时间为人类可读的字符串
        
        Args:
            seconds: 秒数
            
        Returns:
            格式化后的时间字符串
        """
        if seconds < 60:
            return f"{seconds:.1f}秒"
        elif seconds < 3600:
            minutes, seconds = divmod(seconds, 60)
            return f"{int(minutes)}分{int(seconds)}秒"
        else:
            hours, remainder = divmod(seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{int(hours)}时{int(minutes)}分{int(seconds)}秒"
    
    def _check_keyword_matches(self, opinion: str, keywords: Dict[str, float]) -> Tuple[List[str], float, float]:
        """
        检查面试意见中的关键词匹配
        
        Args:
            opinion: 面试意见文本
            keywords: 关键词字典，键为关键词，值为权重
            
        Returns:
            (匹配的关键词列表, 匹配的关键词数量, 加权得分)
        """
        matches = []
        total_weight = sum(keywords.values())
        matched_weight = 0.0
        
        # 对每个关键词进行匹配
        for keyword, weight in keywords.items():
            if self._keyword_match(opinion, keyword):
                matches.append(keyword)
                matched_weight += weight
        
        # 计算加权覆盖率
        weighted_coverage = matched_weight / max(total_weight, 1)
        
        return matches, len(matches), weighted_coverage
    
    def _keyword_match(self, text: str, keyword: str) -> bool:
        """
        检查文本是否包含关键词（支持模糊匹配）
        
        Args:
            text: 待检查文本
            keyword: 关键词
            
        Returns:
            是否匹配
        """
        # 使用正则表达式进行大小写不敏感的匹配
        pattern = re.compile(re.escape(keyword), re.IGNORECASE)
        return bool(pattern.search(text))
    

    
    def update_custom_keywords(self, custom_keywords_path: str):
        """
        更新自定义关键词库路径并重新加载
        
        Args:
            custom_keywords_path: 新的自定义关键词库路径
        """
        self.custom_keywords_path = custom_keywords_path
        self._load_keywords()
    
    def get_keyword_categories(self) -> List[str]:
        """
        获取所有可用的关键词类别
        
        Returns:
            关键词类别列表
        """
        return list(self.keywords.keys())

# 用于直接测试的函数
def check_quality_from_excel(excel_path: str, 
                           output_path: str, 
                           opinion_column: str = "面试意见",
                           custom_keywords_path: Optional[str] = None,
                           position_type: str = "general",
                           use_semantic: bool = True,
                           parallel: bool = True,
                           max_workers: int = None,
                           show_progress: bool = True):
    """
    从Excel文件读取面试意见并进行质量检核
    
    Args:
        excel_path: Excel文件路径
        output_path: 输出文件路径
        opinion_column: 面试意见所在列名
        custom_keywords_path: 自定义关键词库路径
        position_type: 岗位类型，默认为general
        use_semantic: 是否使用语义相似度计算
        parallel: 是否使用并行处理，默认为True
        max_workers: 并行工作线程数，默认为CPU核心数
        show_progress: 是否显示处理进度和预估时间，默认为True
    """
    # 读取Excel文件
    if show_progress:
        print(f"正在读取文件: {excel_path}")
    df = pd.read_excel(excel_path)
    
    # 创建质量检核器
    checker = QualityChecker(custom_keywords_path)
    
    # 执行质量检核
    result_df = checker.check_quality(
        df, 
        opinion_column=opinion_column,
        position_type=position_type,
        use_semantic=use_semantic,
        parallel=parallel,
        max_workers=max_workers,
        show_progress=show_progress
    )
    
    # 保存结果
    result_df.to_excel(output_path, index=False)
    if show_progress:
        print(f"质量检核完成，结果已保存到: {output_path}")
        print(f"共处理 {len(df)} 条面试意见，其中合格 {sum(result_df['质量检核结果'] == '合格')} 条")


if __name__ == "__main__":
    # 示例用法
    input_file = "面试意见.xlsx"
    output_file = "面试意见质量检核结果.xlsx"
    opinion_column = "面试意见"
    custom_keywords_path = None
    position_type = "general"
    use_semantic = True
    parallel = True
    max_workers = None
    show_progress = True
    
    check_quality_from_excel(
        excel_path=input_file,
        output_path=output_file,
        opinion_column=opinion_column,
        custom_keywords_path=custom_keywords_path,
        position_type=position_type,
        use_semantic=use_semantic,
        parallel=parallel,
        max_workers=max_workers,
        show_progress=show_progress
    )