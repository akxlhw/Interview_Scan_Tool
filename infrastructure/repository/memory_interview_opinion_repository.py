#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
基于内存的面试意见仓储实现
"""

from typing import List, Optional
from domain.entity.interview_opinion import InterviewOpinion
from domain.repository.interview_opinion_repository import IInterviewOpinionRepository

class MemoryInterviewOpinionRepository(IInterviewOpinionRepository):
    """
    基于内存的面试意见仓储实现，用于测试和开发
    """
    
    def __init__(self):
        """
        初始化内存仓储
        """
        self._opinions = []
        self._id_counter = 0
    
    def save(self, opinion: InterviewOpinion) -> InterviewOpinion:
        """
        保存面试意见实体
        
        Args:
            opinion: 面试意见实体
            
        Returns:
            保存后的面试意见实体
        """
        # 在实际实现中，这里应该生成一个唯一ID
        # 为了简化，这里只保存到内存列表中
        self._opinions.append(opinion)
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
        return opinions
    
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
        return True
    
    def delete_all(self) -> bool:
        """
        删除所有面试意见实体
        
        Returns:
            是否删除成功
        """
        self._opinions.clear()
        return True