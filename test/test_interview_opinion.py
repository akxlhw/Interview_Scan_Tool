#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
面试意见实体单元测试
"""

import pytest
from domain.entity.interview_opinion import InterviewOpinion
from application.factory.interview_opinion_factory import InterviewOpinionFactory

def test_create_interview_opinion(interview_opinion_factory):
    """
    测试创建面试意见实体
    """
    # 使用工厂创建面试意见实体
    opinion = interview_opinion_factory.create_interview_opinion(
        file_number="1001",
        candidate_name="张三",
        department="技术部",
        interviewer_name="李四",
        interviewer_role="技术面试官",
        opinion="候选人技术能力很强，沟通能力也不错，但是缺乏项目经验",
        opinion_type="专业面试1",
        conclusion="A"
    )
    
    # 验证实体属性
    assert isinstance(opinion, InterviewOpinion)
    assert opinion.file_number == "1001"
    assert opinion.candidate_name == "张三"
    assert opinion.department == "技术部"
    assert opinion.interviewer_name == "李四"
    assert opinion.interviewer_role == "技术面试官"
    assert opinion.opinion == "候选人技术能力很强，沟通能力也不错，但是缺乏项目经验"
    assert opinion.opinion_type == "专业面试1"
    assert opinion.conclusion == "A"
    assert opinion.word_count > 0

def test_add_quality_result(sample_interview_opinion):
    """
    测试添加质量检核结果
    """
    # 初始状态
    assert sample_interview_opinion.quality_result is None
    assert sample_interview_opinion.negative_keywords is None
    assert sample_interview_opinion.negative_keyword_count == 0
    assert sample_interview_opinion.strong_keyword_count == 0
    
    # 添加质量检核结果
    sample_interview_opinion.add_quality_result(
        result="合格",
        negative_keywords="缺乏",
        negative_keyword_count=1,
        strong_keyword_count=2
    )
    
    # 验证结果
    assert sample_interview_opinion.quality_result == "合格"
    assert sample_interview_opinion.negative_keywords == "缺乏"
    assert sample_interview_opinion.negative_keyword_count == 1
    assert sample_interview_opinion.strong_keyword_count == 2

def test_add_consistency_result(sample_interview_opinion):
    """
    测试添加一致性检查结果
    """
    # 初始状态
    assert sample_interview_opinion.consistency_result is None
    
    # 添加一致性检查结果
    sample_interview_opinion.add_consistency_result(result="合格")
    
    # 验证结果
    assert sample_interview_opinion.consistency_result == "合格"

def test_is_qualified(sample_interview_opinion):
    """
    测试判断面试意见是否合格
    """
    # 初始状态：不合格
    assert not sample_interview_opinion.is_qualified()
    
    # 添加合格的质量检核结果
    sample_interview_opinion.add_quality_result(result="合格")
    
    # 仍不合格，因为一致性检查结果为空
    assert not sample_interview_opinion.is_qualified()
    
    # 添加合格的一致性检查结果
    sample_interview_opinion.add_consistency_result(result="合格")
    
    # 现在应该合格
    assert sample_interview_opinion.is_qualified()
    
    # 改为不合格的质量检核结果
    sample_interview_opinion.add_quality_result(result="不合格")
    
    # 现在应该不合格
    assert not sample_interview_opinion.is_qualified()