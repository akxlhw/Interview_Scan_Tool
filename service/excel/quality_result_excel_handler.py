#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
质量检核结果Excel处理类
"""

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter
from openpyxl import styles
from ..excel.base_excel_handler import BaseExcelHandler
from ..utils import logger, ErrorHandler

class QualityResultExcelHandler(BaseExcelHandler):
    """
    质量检核结果Excel处理类，专门用于处理质量检核结果的Excel写入
    """
    
    def __init__(self):
        """
        初始化质量检核结果Excel处理类
        """
        super().__init__()
        self.name = "QualityResultExcelHandler"
    
    @ErrorHandler.handle_exception
    def write(self, df_or_dict, file_path: str) -> None:
        """
        写入质量检核结果到Excel文件
        
        Args:
            df_or_dict: 要写入的数据，必须是包含质量检核结果的DataFrame
            file_path: 输出文件路径
        """
        logger.info(f"正在写入质量检核结果到Excel文件: {file_path}")
        
        if isinstance(df_or_dict, dict):
            logger.error(f"质量检核结果必须是DataFrame类型，当前类型: {type(df_or_dict).__name__}")
            super().write(df_or_dict, file_path)
            return
        
        df = df_or_dict.copy()
        
        wb = Workbook()
        ws = wb.active
        ws.title = "面试意见质量检核结果"
        
        # 添加数据到工作表
        for r in dataframe_to_rows(df, index=False, header=True):
            ws.append(r)
        
        # 设置标题行样式
        for cell in ws[1]:
            cell.font = Font(bold=True)
        
        # 获取列名与列索引的映射
        header_row = ws[1]
        column_mapping = {cell.value: cell.column_letter for cell in header_row}
        
        # 定义颜色样式
        red_fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
        green_fill = PatternFill(start_color="00FF00", end_color="00FF00", fill_type="solid")
        yellow_fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
        white_font = Font(color="FFFFFF")
        red_font = Font(color="FF0000")
        normal_font = Font(color="000000")
        
        # 遍历每一行数据
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row), start=2):
            # 获取质量检核结果
            quality_result = ""
            quality_col_letter = column_mapping.get("质量检核结果")
            if quality_col_letter:
                quality_cell = ws[f"{quality_col_letter}{row_idx}"]
                quality_result = str(quality_cell.value) if quality_cell.value else ""
            
            # 处理质量检核结果列样式
            if quality_col_letter:
                quality_cell = ws[f"{quality_col_letter}{row_idx}"]
                if quality_result == "未通过":
                    quality_cell.fill = red_fill
                    quality_cell.font = white_font
                elif quality_result == "通过":
                    quality_cell.fill = green_fill
                    quality_cell.font = white_font
            
            # 处理评价列样式
            evaluation_col_letter = column_mapping.get("评价")
            if evaluation_col_letter:
                evaluation_cell = ws[f"{evaluation_col_letter}{row_idx}"]
                try:
                    score = float(evaluation_cell.value)
                    if score < 60:
                        evaluation_cell.fill = red_fill
                        evaluation_cell.font = white_font
                    elif score < 80:
                        evaluation_cell.fill = yellow_fill
                    else:
                        evaluation_cell.fill = green_fill
                        evaluation_cell.font = white_font
                except:
                    pass
            
            # 标红负向关键词
            negative_keywords_col_letter = column_mapping.get("负向关键词")
            if negative_keywords_col_letter:
                negative_keywords_cell = ws[f"{negative_keywords_col_letter}{row_idx}"]
                negative_keywords = str(negative_keywords_cell.value) if negative_keywords_cell.value else ""
                
                if negative_keywords:
                    # 将负向关键词字符串转换为列表
                    negative_keywords_list = [kw.strip() for kw in negative_keywords.split('、') if kw.strip()]
                    if negative_keywords_list:
                        # 按长度排序，优先匹配长关键词
                        negative_keywords_list = sorted(negative_keywords_list, key=len, reverse=True)
                        
                        # 处理所有面试意见列
                        opinion_columns = [col for col in column_mapping.keys() 
                                        if "面试意见" in col or "综合评价意见" in col]
                        
                        for opinion_col in opinion_columns:
                            opinion_col_letter = column_mapping.get(opinion_col)
                            if opinion_col_letter:
                                opinion_cell = ws[f"{opinion_col_letter}{row_idx}"]
                                opinion_text = str(opinion_cell.value) if opinion_cell.value else ""
                                
                                if opinion_text:
                                    # 使用富文本标红负向关键词
                                    from openpyxl.cell.text import InlineFont
                                    from openpyxl.cell.rich_text import TextBlock, CellRichText
                                    
                                    # 初始化富文本内容
                                    rich_text = []
                                    current_pos = 0
                                    
                                    # 遍历所有负向关键词，标红匹配的部分
                                    for keyword in negative_keywords_list:
                                        keyword_len = len(keyword)
                                        pos = opinion_text.find(keyword, current_pos)
                                        
                                        if pos != -1:
                                            # 添加关键词前的普通文本
                                            if pos > current_pos:
                                                rich_text.append(opinion_text[current_pos:pos])
                                            
                                            # 添加标红的关键词
                                            rich_text.append(TextBlock(red_font, keyword))
                                            
                                            # 更新当前位置
                                            current_pos = pos + keyword_len
                                    
                                    # 添加剩余的普通文本
                                    if current_pos < len(opinion_text):
                                        rich_text.append(opinion_text[current_pos:])
                                    
                                    # 设置富文本到单元格
                                    if rich_text:
                                        opinion_cell.value = CellRichText(*rich_text)
        
        # 自动调整列宽
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)  # 限制最大宽度为50
            ws.column_dimensions[column_letter].width = adjusted_width
        
        wb.save(file_path)