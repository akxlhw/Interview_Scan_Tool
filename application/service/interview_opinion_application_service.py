#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见应用服务，协调领域对象，处理业务流程
"""

from typing import List, Dict, Optional
from domain.entity.interview_opinion import InterviewOpinion
from domain.repository.interview_opinion_repository import IInterviewOpinionRepository
from domain.service.interview_opinion_service import IInterviewOpinionService
from domain.rule.quality_check_rule import WordCountRule, StrongKeywordRule

class InterviewOpinionApplicationService:
    """
    面试意见应用服务，协调领域对象，处理业务流程
    """
    
    def __init__(self, 
                 interview_opinion_repository: IInterviewOpinionRepository,
                 interview_opinion_service: IInterviewOpinionService):
        """
        初始化面试意见应用服务
        
        Args:
            interview_opinion_repository: 面试意见仓储
            interview_opinion_service: 面试意见领域服务
        """
        self.interview_opinion_repository = interview_opinion_repository
        self.interview_opinion_service = interview_opinion_service
    
    def process_interview_opinions(self, 
                                 opinions: List[InterviewOpinion],
                                 position_type: str = "general",
                                 use_semantic: bool = True) -> List[InterviewOpinion]:
        """
        处理面试意见，包括质量检核、一致性检查等
        
        Args:
            opinions: 面试意见实体列表
            position_type: 岗位类型
            use_semantic: 是否使用语义相似度
            
        Returns:
            处理后的面试意见实体列表
        """
        processed_opinions = []
        
        # 处理每个面试意见
        for opinion in opinions:
            # 检查质量
            quality_result = self.interview_opinion_service.check_quality(opinion, position_type)
            processed_opinions.append(quality_result)
            
            # 检查一致性
            consistency_result = self.interview_opinion_service.check_consistency(quality_result)
            processed_opinions[-1] = consistency_result
        
        # 保存处理结果
        self.interview_opinion_repository.save_all(processed_opinions)
        
        return processed_opinions
    
    def check_duplicate(self, opinions: List[InterviewOpinion]) -> Dict[str, List[Dict]]:
        """
        检查面试意见重复
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            查重结果
        """
        return self.interview_opinion_service.check_duplicate(opinions)
    
    def get_qualified_opinions(self) -> List[InterviewOpinion]:
        """
        获取所有合格的面试意见
        
        Returns:
            合格的面试意见实体列表
        """
        all_opinions = self.interview_opinion_repository.find_all()
        return [opinion for opinion in all_opinions if opinion.is_qualified()]
    
    def get_unqualified_opinions(self) -> List[InterviewOpinion]:
        """
        获取所有不合格的面试意见
        
        Returns:
            不合格的面试意见实体列表
        """
        return self.interview_opinion_repository.find_unqualified()
    
    def get_opinions_by_candidate(self, candidate_name: str) -> List[InterviewOpinion]:
        """
        根据候选人姓名获取面试意见
        
        Args:
            candidate_name: 候选人姓名
            
        Returns:
            面试意见实体列表
        """
        return self.interview_opinion_repository.find_by_candidate(candidate_name)
    
    def get_opinions_by_interviewer(self, interviewer_name: str) -> List[InterviewOpinion]:
        """
        根据面试官姓名获取面试意见
        
        Args:
            interviewer_name: 面试官姓名
            
        Returns:
            面试意见实体列表
        """
        return self.interview_opinion_repository.find_by_interviewer(interviewer_name)
    
    def save_opinion(self, opinion: InterviewOpinion) -> InterviewOpinion:
        """
        保存面试意见
        
        Args:
            opinion: 面试意见实体
            
        Returns:
            保存后的面试意见实体
        """
        return self.interview_opinion_repository.save(opinion)
    
    def save_all_opinions(self, opinions: List[InterviewOpinion]) -> List[InterviewOpinion]:
        """
        批量保存面试意见
        
        Args:
            opinions: 面试意见实体列表
            
        Returns:
            保存后的面试意见实体列表
        """
        return self.interview_opinion_repository.save_all(opinions)