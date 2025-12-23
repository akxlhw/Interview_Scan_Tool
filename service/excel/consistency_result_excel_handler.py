#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
一致性检查结果Excel处理类
"""

import pandas as pd
import xlsxwriter
from ..excel.base_excel_handler import BaseExcelHandler
from ..utils import logger, ErrorHandler

class ConsistencyResultExcelHandler(BaseExcelHandler):
    """
    一致性检查结果Excel处理类，专门用于处理一致性检查结果的Excel写入
    """
    
    def __init__(self):
        """
        初始化一致性检查结果Excel处理类
        """
        super().__init__()
        self.name = "ConsistencyResultExcelHandler"
    
    @ErrorHandler.handle_exception
    def write(self, df_or_dict, file_path: str) -> None:
        """
        写入一致性检查结果到Excel文件
        
        Args:
            df_or_dict: 要写入的数据，必须是包含一致性检查结果的DataFrame
            file_path: 输出文件路径
        """
        logger.info(f"正在写入一致性检查结果到Excel文件: {file_path}")
        
        if isinstance(df_or_dict, dict):
            logger.error(f"一致性检查结果必须是DataFrame类型，当前类型: {type(df_or_dict).__name__}")
            super().write(df_or_dict, file_path)
            return
        
        df = df_or_dict.copy()
        
        # 检查是否是一致性检查结果
        is_consistency_result = any(col.endswith("-负向关键词") for col in df.columns)
        
        if is_consistency_result:
            # 使用xlsxwriter引擎来支持富文本
            with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
                # 先将数据写入Excel，然后再处理富文本
                df.to_excel(writer, sheet_name='一致性检查结果', index=False)
                workbook = writer.book
                worksheet = writer.sheets['一致性检查结果']
                red = workbook.add_format({'font_color': 'red'})
                
                # 获取列名与索引的映射
                col_map = {c: i for i, c in enumerate(df.columns)}
                
                # 处理每一行数据
                for row_idx, row in df.iterrows():
                    # 找到所有负向关键词列
                    negative_keyword_cols = [col for col in df.columns if col.endswith("-负向关键词")]
                    
                    for negative_col in negative_keyword_cols:
                        # 获取对应的面试意见列
                        opinion_col = negative_col.replace("-负向关键词", "-综合评价意见")
                        
                        if opinion_col in df.columns:
                            # 获取负向关键词
                            negative_keywords_str = str(row[negative_col]) if pd.notna(row[negative_col]) else ""
                            if negative_keywords_str:
                                # 转换为列表
                                negative_keywords = [kw.strip() for kw in negative_keywords_str.split('、') if kw.strip()]
                                if negative_keywords:
                                    # 按长度排序，优先匹配长关键词
                                    negative_keywords = sorted(negative_keywords, key=len, reverse=True)
                                    
                                    # 获取面试意见文本
                                    opinion_text = str(row[opinion_col]) if pd.notna(row[opinion_col]) else ""
                                    
                                    if opinion_text:
                                        # 标红负向关键词
                                        col_idx = col_map[opinion_col]
                                        self._write_rich(worksheet, row_idx+1, col_idx, opinion_text, negative_keywords, red)
        else:
            # 直接写入，不处理富文本
            super().write(df, file_path)
    
    @staticmethod
    def _write_rich(worksheet, row, col, text, keywords, red_format):
        """
        写入富文本，标红指定关键词
        
        Args:
            worksheet: xlsxwriter工作表对象
            row: 行索引
            col: 列索引
            text: 原始文本
            keywords: 要标红的关键词列表
            red_format: 标红格式
        """
        worksheet.write_blank(row, col, None)  # 先清空原内容
        keywords = sorted(keywords, key=len, reverse=True)
        used = set()
        segments = []
        i = 0
        while i < len(text):
            match = None
            for kw in keywords:
                if kw and kw not in used and text[i:i+len(kw)] == kw:
                    match = kw
                    break
            if match:
                segments.append(red_format)
                segments.append(match)
                used.add(match)
                i += len(match)
            else:
                # 合并普通字符
                start = i
                while i < len(text):
                    found = False
                    for kw in keywords:
                        if kw and kw not in used and text[i:i+len(kw)] == kw:
                            found = True
                            break
                    if found:
                        break
                    i += 1
                segments.append(text[start:i])
        worksheet.write_rich_string(row, col, *segments)