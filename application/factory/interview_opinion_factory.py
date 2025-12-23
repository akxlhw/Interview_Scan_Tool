#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见工厂，用于创建面试意见实体和相关服务
"""

from typing import List, Optional
from domain.entity.interview_opinion import InterviewOpinion
from domain.repository.interview_opinion_repository import IInterviewOpinionRepository
from domain.service.interview_opinion_service import IInterviewOpinionService
from infrastructure.repository.memory_interview_opinion_repository import MemoryInterviewOpinionRepository
from infrastructure.repository.excel_interview_opinion_repository import ExcelInterviewOpinionRepository

class InterviewOpinionFactory:
    """
    面试意见工厂，用于创建面试意见实体和相关服务
    实现工厂模式，隐藏对象创建的复杂性
    """
    
    @staticmethod
    def create_interview_opinion(
        file_number: str,
        candidate_name: str,
        department: str,
        interviewer_name: str,
        interviewer_role: str,
        opinion: str,
        opinion_type: str,
        conclusion: Optional[str] = None
    ) -> InterviewOpinion:
        """
        创建面试意见实体
        
        Args:
            file_number: 应聘档案编号
            candidate_name: 候选人姓名
            department: 招聘部门
            interviewer_name: 面试官姓名
            interviewer_role: 面试官角色
            opinion: 面试意见
            opinion_type: 面试意见类型
            conclusion: 综合评价结论
            
        Returns:
            面试意见实体
        """
        return InterviewOpinion(
            file_number=file_number,
            candidate_name=candidate_name,
            department=department,
            interviewer_name=interviewer_name,
            interviewer_role=interviewer_role,
            opinion=opinion,
            opinion_type=opinion_type,
            conclusion=conclusion
        )
    
    @staticmethod
    def create_repository(repo_type: str, **kwargs) -> IInterviewOpinionRepository:
        """
        创建面试意见仓储
        
        Args:
            repo_type: 仓储类型，可选值：memory, excel
            **kwargs: 仓储初始化参数
            
        Returns:
            面试意见仓储实例
        """
        if repo_type == "memory":
            return MemoryInterviewOpinionRepository()
        elif repo_type == "excel":
            file_path = kwargs.get("file_path", "result.xlsx")
            return ExcelInterviewOpinionRepository(file_path)
        else:
            raise ValueError(f"不支持的仓储类型: {repo_type}")
    
    @staticmethod
    def create_service(service_type: str, repository: IInterviewOpinionRepository, **kwargs) -> IInterviewOpinionService:
        """
        创建面试意见服务
        
        Args:
            service_type: 服务类型，可选值：default
            repository: 面试意见仓储
            **kwargs: 服务初始化参数
            
        Returns:
            面试意见服务实例
        """
        if service_type == "default":
            from domain.service.impl.interview_opinion_service_impl import InterviewOpinionServiceImpl
            return InterviewOpinionServiceImpl(repository, **kwargs)
        else:
            raise ValueError(f"不支持的服务类型: {service_type}")