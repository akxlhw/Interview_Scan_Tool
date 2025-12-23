#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见仓储接口
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from ..entity.interview_opinion import InterviewOpinion

class IInterviewOpinionRepository(ABC):
    """
    面试意见仓储接口，定义对面试意见实体的CRUD操作
    """
    
    @abstractmethod
    def save(self, opinion: InterviewOpinion) -> InterviewOpinion:
        """
        保存面试意见实体
        
        Args:
            opinion: 面试意见实体
            
        Returns:
            保存后的面试意见实体
        """
        pass
    
    @abstractmethod
    def save_all(self, opinions: List[InterviewOpinion]) -> List[InterviewOpinion]:
        """
        批量保存面试意见实体
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            保存后的面试意见实体列表
        """
        pass
    
    @abstractmethod
    def find_by_id(self, opinion_id: str) -> Optional[InterviewOpinion]:
        """
        根据ID查找面试意见实体
        
        Args:
            opinion_id: 面试意见ID
            
        Returns:
            面试意见实体，如不存在则返回None
        """
        pass
    
    @abstractmethod
    def find_all(self) -> List[InterviewOpinion]:
        """
        查找所有面试意见实体
        
        Returns:
            面试意见实体列表
        """
        pass
    
    @abstractmethod
    def find_by_candidate(self, candidate_name: str) -> List[InterviewOpinion]:
        """
        根据候选人姓名查找面试意见实体
        
        Args:
            candidate_name: 候选人姓名
            
        Returns:
            面试意见实体列表
        """
        pass
    
    @abstractmethod
    def find_by_interviewer(self, interviewer_name: str) -> List[InterviewOpinion]:
        """
        根据面试官姓名查找面试意见实体
        
        Args:
            interviewer_name: 面试官姓名
            
        Returns:
            面试意见实体列表
        """
        pass
    
    @abstractmethod
    def find_unqualified(self) -> List[InterviewOpinion]:
        """
        查找不合格的面试意见实体
        
        Returns:
            不合格的面试意见实体列表
        """
        pass
    
    @abstractmethod
    def delete(self, opinion_id: str) -> bool:
        """
        删除面试意见实体
        
        Args:
            opinion_id: 面试意见ID
            
        Returns:
            是否删除成功
        """
        pass
    
    @abstractmethod
    def delete_all(self) -> bool:
        """
        删除所有面试意见实体
        
        Returns:
            是否删除成功
        """
        pass