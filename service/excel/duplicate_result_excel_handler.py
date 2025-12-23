#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
查重结果Excel处理类
"""

import pandas as pd
import xlsxwriter
from ..excel.base_excel_handler import BaseExcelHandler
from ..utils import TextUtils, logger, ErrorHandler

class DuplicateResultExcelHandler(BaseExcelHandler):
    """
    查重结果Excel处理类，专门用于处理查重结果的Excel写入
    """
    
    def __init__(self):
        """
        初始化查重结果Excel处理类
        """
        super().__init__()
        self.name = "DuplicateResultExcelHandler"
    
    @ErrorHandler.handle_exception
    def write(self, df_or_dict, file_path: str) -> None:
        """
        写入查重结果到Excel文件
        
        Args:
            df_or_dict: 要写入的数据，必须是包含self_copy和other_copy的字典
            file_path: 输出文件路径
        """
        logger.info(f"正在写入查重结果到Excel文件: {file_path}")
        
        if not isinstance(df_or_dict, dict):
            logger.error(f"查重结果必须是字典类型，当前类型: {type(df_or_dict).__name__}")
            super().write(df_or_dict, file_path)
            return
        
        # 处理查重结果
        with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
            for key, sheet_name in [('self_copy', '面试官拷贝自己'), ('other_copy', '面试官拷贝他人')]:
                if key in df_or_dict:
                    df_raw = df_or_dict[key].copy()
                    df = df_raw.copy()
                    # 先将意见列内容置空
                    for col in ["面试意见1", "面试意见2", "前序面试意见", "后序面试意见"]:
                        if col in df.columns:
                            df[col] = ""
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    workbook = writer.book
                    worksheet = writer.sheets[sheet_name]
                    red = workbook.add_format({'font_color': 'red'})
                    # 找到意见列
                    col_map = {c: i for i, c in enumerate(df.columns)}
                    op1_col = None
                    op2_col = None
                    for c in df.columns:
                        if c in ["面试意见1", "前序面试意见"]:
                            op1_col = col_map[c]
                        if c in ["面试意见2", "后序面试意见"]:
                            op2_col = col_map[c]
                    # 标红公共片段
                    for row_idx, row in enumerate(df_raw.itertuples(index=False), start=0):
                        if op1_col is not None and op2_col is not None:
                            text1 = str(getattr(row, df.columns[op1_col]))
                            text2 = str(getattr(row, df.columns[op2_col]))
                            commons = TextUtils.find_all_common_substrings(text1, text2)
                            if commons:
                                self._write_rich(worksheet, row_idx+1, op1_col, text1, commons, red)
                                self._write_rich(worksheet, row_idx+1, op2_col, text2, commons, red)
    
    @staticmethod
    def _write_rich(worksheet, row, col, text, commons, red_format):
        """
        写入富文本，标红公共片段
        
        Args:
            worksheet: xlsxwriter工作表对象
            row: 行索引
            col: 列索引
            text: 原始文本
            commons: 公共片段列表
            red_format: 标红格式
        """
        worksheet.write_blank(row, col, None)  # 先清空原内容
        commons = sorted(commons, key=len, reverse=True)
        used = set()
        segments = []
        i = 0
        while i < len(text):
            match = None
            for c in commons:
                if c and c not in used and text[i:i+len(c)] == c:
                    match = c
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
                    for c in commons:
                        if c and c not in used and text[i:i+len(c)] == c:
                            found = True
                            break
                    if found:
                        break
                    i += 1
                segments.append(text[start:i])
        worksheet.write_rich_string(row, col, *segments)