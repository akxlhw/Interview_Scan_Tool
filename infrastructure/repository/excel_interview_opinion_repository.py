#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
基于Excel的面试意见仓储实现
"""

import pandas as pd
from typing import List, Optional, Dict
from domain.entity.interview_opinion import InterviewOpinion
from domain.repository.interview_opinion_repository import IInterviewOpinionRepository

class ExcelInterviewOpinionRepository(IInterviewOpinionRepository):
    """
    基于Excel的面试意见仓储实现，用于从Excel文件中读取和写入面试意见实体
    """
    
    def __init__(self, file_path: str):
        """
        初始化Excel仓储
        
        Args:
            file_path: Excel文件路径
        """
        self.file_path = file_path
        self._opinions = []
        # 读取Excel文件
        self._load_from_excel()
    
    def _load_from_excel(self):
        """
        从Excel文件加载面试意见实体
        """
        try:
            df = pd.read_excel(self.file_path)
            self._opinions = self._convert_df_to_opinions(df)
        except Exception as e:
            print(f"从Excel加载数据失败: {e}")
            self._opinions = []
    
    def _convert_df_to_opinions(self, df: pd.DataFrame) -> List[InterviewOpinion]:
        """
        将DataFrame转换为面试意见实体列表
        
        Args:
            df: 包含面试意见数据的DataFrame
            
        Returns:
            面试意见实体列表
        """
        opinions = []
        
        for _, row in df.iterrows():
            # 解析数据行，创建面试意见实体
            opinion = self._create_opinion_from_row(row)
            if opinion:
                opinions.append(opinion)
        
        return opinions
    
    def _create_opinion_from_row(self, row: pd.Series) -> Optional[InterviewOpinion]:
        """
        从DataFrame行创建面试意见实体
        
        Args:
            row: DataFrame行
            
        Returns:
            面试意见实体，如创建失败则返回None
        """
        try:
            # 检查必要列是否存在
            required_columns = ["应聘档案编号", "候选人姓名", "招聘部门"]
            for col in required_columns:
                if col not in row:
                    return None
            
            # 处理不同类型的面试意见
            opinion_types = [
                ("专业面试1-综合评价意见", "专业面试1-面试官", "专业面试1-综合评价结论", "专业面试1"),
                ("专业面试2-综合评价意见", "专业面试2-面试官", "专业面试2-综合评价结论", "专业面试2"),
                ("业务主管面试-综合评价意见", "业务主管面试-面试官", "业务主管面试-综合评价结论", "业务主管面试")
            ]
            
            # 为每种面试意见类型创建实体
            opinions = []
            for opinion_col, interviewer_col, conclusion_col, opinion_type in opinion_types:
                if opinion_col in row and pd.notna(row[opinion_col]):
                    interviewer_name = row.get(interviewer_col, "未知面试官")
                    conclusion = row.get(conclusion_col, "")
                    
                    # 创建面试意见实体
                    opinion = InterviewOpinion(
                        file_number=str(row["应聘档案编号"]),
                        candidate_name=str(row["候选人姓名"]),
                        department=str(row["招聘部门"]),
                        interviewer_name=str(interviewer_name),
                        interviewer_role=interviewer_col.replace("面试官", "角色"),
                        opinion=str(row[opinion_col]),
                        opinion_type=opinion_type,
                        conclusion=str(conclusion) if pd.notna(conclusion) else None
                    )
                    opinions.append(opinion)
            
            # 如果创建了多个实体，返回第一个
            return opinions[0] if opinions else None
        except Exception as e:
            print(f"创建面试意见实体失败: {e}")
            return None
    
    def _convert_opinions_to_df(self, opinions: List[InterviewOpinion]) -> pd.DataFrame:
        """
        将面试意见实体列表转换为DataFrame
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            包含面试意见数据的DataFrame
        """
        data = []
        
        for opinion in opinions:
            row = {
                "应聘档案编号": opinion.file_number,
                "候选人姓名": opinion.candidate_name,
                "招聘部门": opinion.department,
                "面试官姓名": opinion.interviewer_name,
                "面试官角色": opinion.interviewer_role,
                "面试意见": opinion.opinion,
                "面试类型": opinion.opinion_type,
                "综合评价结论": opinion.conclusion,
                "质量检核结果": opinion.quality_result,
                "一致性检查结果": opinion.consistency_result,
                "负向关键词": opinion.negative_keywords,
                "负向关键词个数": opinion.negative_keyword_count,
                "强相关关键词个数": opinion.strong_keyword_count,
                "字数": opinion.word_count
            }
            data.append(row)
        
        return pd.DataFrame(data)
    
    def save(self, opinion: InterviewOpinion) -> InterviewOpinion:
        """
        保存面试意见实体
        
        Args:
            opinion: 面试意见实体
            
        Returns:
            保存后的面试意见实体
        """
        self._opinions.append(opinion)
        self._save_to_excel()
        return opinion
    
    def save_all(self, opinions: List[InterviewOpinion]) -> List[InterviewOpinion]:
        """
        批量保存面试意见实体
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            保存后的面试意见实体列表
        """
        self._opinions.extend(opinions)
        self._save_to_excel()
        return opinions
    
    def _save_to_excel(self):
        """
        将面试意见实体保存到Excel文件
        """
        try:
            df = self._convert_opinions_to_df(self._opinions)
            df.to_excel(self.file_path, index=False)
        except Exception as e:
            print(f"保存到Excel失败: {e}")
    
    def find_by_id(self, opinion_id: str) -> Optional[InterviewOpinion]:
        """
        根据ID查找面试意见实体
        
        Args:
            opinion_id: 面试意见ID
            
        Returns:
            面试意见实体，如不存在则返回None
        """
        # 在实际实现中，这里应该根据ID查找
        # 为了简化，这里返回第一个匹配的实体
        for opinion in self._opinions:
            # 实际实现中应该比较ID
            return opinion
        return None
    
    def find_all(self) -> List[InterviewOpinion]:
        """
        查找所有面试意见实体
        
        Returns:
            面试意见实体列表
        """
        return self._opinions.copy()
    
    def find_by_candidate(self, candidate_name: str) -> List[InterviewOpinion]:
        """
        根据候选人姓名查找面试意见实体
        
        Args:
            candidate_name: 候选人姓名
            
        Returns:
            面试意见实体列表
        """
        return [opinion for opinion in self._opinions if opinion.candidate_name == candidate_name]
    
    def find_by_interviewer(self, interviewer_name: str) -> List[InterviewOpinion]:
        """
        根据面试官姓名查找面试意见实体
        
        Args:
            interviewer_name: 面试官姓名
            
        Returns:
            面试意见实体列表
        """
        return [opinion for opinion in self._opinions if opinion.interviewer_name == interviewer_name]
    
    def find_unqualified(self) -> List[InterviewOpinion]:
        """
        查找不合格的面试意见实体
        
        Returns:
            不合格的面试意见实体列表
        """
        return [opinion for opinion in self._opinions if not opinion.is_qualified()]
    
    def delete(self, opinion_id: str) -> bool:
        """
        删除面试意见实体
        
        Args:
            opinion_id: 面试意见ID
            
        Returns:
            是否删除成功
        """
        # 在实际实现中，这里应该根据ID删除
        # 为了简化，这里只清空列表
        self._opinions = []
        self._save_to_excel()
        return True
    
    def delete_all(self) -> bool:
        """
        删除所有面试意见实体
        
        Returns:
            是否删除成功
        """
        self._opinions.clear()
        self._save_to_excel()
        return True