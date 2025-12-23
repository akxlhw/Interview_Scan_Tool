#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试配置文件，用于设置测试环境和共享测试资源
"""

import pytest
from application.factory.interview_opinion_factory import InterviewOpinionFactory
from domain.repository.interview_opinion_repository import IInterviewOpinionRepository
from domain.service.interview_opinion_service import IInterviewOpinionService

@pytest.fixture
def interview_opinion_factory():
    """
    面试意见工厂测试夹具
    
    Returns:
        面试意见工厂实例
    """
    return InterviewOpinionFactory

@pytest.fixture
def memory_repository():
    """
    内存仓储测试夹具
    
    Returns:
        内存仓储实例
    """
    return InterviewOpinionFactory.create_repository("memory")

@pytest.fixture
def interview_opinion_service(memory_repository):
    """
    面试意见服务测试夹具
    
    Args:
        memory_repository: 内存仓储实例
        
    Returns:
        面试意见服务实例
    """
    return InterviewOpinionFactory.create_service("default", memory_repository)

@pytest.fixture
def sample_interview_opinion():
    """
    示例面试意见实体测试夹具
    
    Returns:
        示例面试意见实体
    """
    return InterviewOpinionFactory.create_interview_opinion(
        file_number="1001",
        candidate_name="张三",
        department="技术部",
        interviewer_name="李四",
        interviewer_role="技术面试官",
        opinion="候选人技术能力很强，沟通能力也不错，但是缺乏项目经验",
        opinion_type="专业面试1",
        conclusion="A"
    )