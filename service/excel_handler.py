import pandas as pd
import re
import xlsxwriter
from .utils import TextUtils, logger, ErrorHandler

class ExcelHandler:
    @staticmethod
    @ErrorHandler.handle_exception
    def read(file_path):
        """
        读取Excel文件
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            读取的数据DataFrame
        """
        logger.info(f"正在读取Excel文件: {file_path}")
        return pd.read_excel(file_path)

    @staticmethod
    @ErrorHandler.handle_exception
    def write(df_or_dict, file_path):
        """
        写入数据到Excel文件
        
        Args:
            df_or_dict: 要写入的数据，可以是DataFrame或字典
            file_path: 输出文件路径
        """
        logger.info(f"正在写入Excel文件: {file_path}")
        
        if isinstance(df_or_dict, dict):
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
                                    ExcelHandler.write_rich(worksheet, row_idx+1, op1_col, text1, commons, red)
                                    ExcelHandler.write_rich(worksheet, row_idx+1, op2_col, text2, commons, red)
        else:
            # 处理非字典输入（一致性检查结果）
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
                                            ExcelHandler.write_rich(worksheet, row_idx+1, col_idx, opinion_text, negative_keywords, red)
            else:
                # 直接写入，不处理富文本
                df.to_excel(file_path, index=False)

    @staticmethod
    def write_rich(worksheet, row, col, text, commons, red_format):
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
    
    @staticmethod
    def write_quality_results(results, output_path):
        """写入质量检核结果"""
        import pandas as pd
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils.dataframe import dataframe_to_rows
        from openpyxl.utils import get_column_letter
        from openpyxl import styles
        
        wb = Workbook()
        ws = wb.active
        ws.title = "面试意见质量检核结果"
        
        # 添加数据到工作表
        for r in dataframe_to_rows(results, index=False, header=True):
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
        
        wb.save(output_path)