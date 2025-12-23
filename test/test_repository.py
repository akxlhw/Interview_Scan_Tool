#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
仓储层单元测试
"""

import pytest
from domain.entity.interview_opinion import InterviewOpinion
from application.factory.interview_opinion_factory import InterviewOpinionFactory

class TestMemoryRepository:
    """
    内存仓储单元测试
    """
    
    def test_save(self, memory_repository, sample_interview_opinion):
        """
        测试保存面试意见实体
        """
        # 保存前
        assert len(memory_repository.find_all()) == 0
        
        # 保存实体
        saved_opinion = memory_repository.save(sample_interview_opinion)
        
        # 验证保存结果
        assert isinstance(saved_opinion, InterviewOpinion)
        assert len(memory_repository.find_all()) == 1
    
    def test_save_all(self, memory_repository):
        """
        测试批量保存面试意见实体
        """
        # 创建多个面试意见实体
        opinions = []
        for i in range(3):
            opinion = InterviewOpinionFactory.create_interview_opinion(
                file_number=f"100{i+1}",
                candidate_name=f"候选人{i+1}",
                department="技术部",
                interviewer_name="李四",
                interviewer_role="技术面试官",
                opinion=f"候选人{i+1}技术能力很强，沟通能力也不错，但是缺乏项目经验",
                opinion_type="专业面试1",
                conclusion="A"
            )
            opinions.append(opinion)
        
        # 保存前
        assert len(memory_repository.find_all()) == 0
        
        # 批量保存实体
        saved_opinions = memory_repository.save_all(opinions)
        
        # 验证保存结果
        assert len(saved_opinions) == 3
        assert len(memory_repository.find_all()) == 3
    
    def test_find_all(self, memory_repository, sample_interview_opinion):
        """
        测试查找所有面试意见实体
        """
        # 保存一个实体
        memory_repository.save(sample_interview_opinion)
        
        # 查找所有实体
        all_opinions = memory_repository.find_all()
        
        # 验证结果
        assert len(all_opinions) == 1
        assert isinstance(all_opinions[0], InterviewOpinion)
        assert all_opinions[0].file_number == sample_interview_opinion.file_number
    
    def test_find_by_candidate(self, memory_repository):
        """
        测试根据候选人姓名查找面试意见实体
        """
        # 创建不同候选人的面试意见
        opinion1 = InterviewOpinionFactory.create_interview_opinion(
            file_number="1001",
            candidate_name="张三",
            department="技术部",
            interviewer_name="李四",
            interviewer_role="技术面试官",
            opinion="候选人技术能力很强，沟通能力也不错，但是缺乏项目经验",
            opinion_type="专业面试1",
            conclusion="A"
        )
        
        opinion2 = InterviewOpinionFactory.create_interview_opinion(
            file_number="1002",
            candidate_name="李四",
            department="技术部",
            interviewer_name="王五",
            interviewer_role="技术面试官",
            opinion="候选人技术能力一般，沟通能力不错，有一定的项目经验",
            opinion_type="专业面试1",
            conclusion="B"
        )
        
        # 保存实体
        memory_repository.save(opinion1)
        memory_repository.save(opinion2)
        
        # 根据候选人姓名查找
        zhang_san_opinions = memory_repository.find_by_candidate("张三")
        li_si_opinions = memory_repository.find_by_candidate("李四")
        
        # 验证结果
        assert len(zhang_san_opinions) == 1
        assert zhang_san_opinions[0].candidate_name == "张三"
        
        assert len(li_si_opinions) == 1
        assert li_si_opinions[0].candidate_name == "李四"
    
    def test_find_by_interviewer(self, memory_repository):
        """
        测试根据面试官姓名查找面试意见实体
        """
        # 创建不同面试官的面试意见
        opinion1 = InterviewOpinionFactory.create_interview_opinion(
            file_number="1001",
            candidate_name="张三",
            department="技术部",
            interviewer_name="李四",
            interviewer_role="技术面试官",
            opinion="候选人技术能力很强，沟通能力也不错，但是缺乏项目经验",
            opinion_type="专业面试1",
            conclusion="A"
        )
        
        opinion2 = InterviewOpinionFactory.create_interview_opinion(
            file_number="1002",
            candidate_name="李四",
            department="技术部",
            interviewer_name="王五",
            interviewer_role="技术面试官",
            opinion="候选人技术能力一般，沟通能力不错，有一定的项目经验",
            opinion_type="专业面试1",
            conclusion="B"
        )
        
        # 保存实体
        memory_repository.save(opinion1)
        memory_repository.save(opinion2)
        
        # 根据面试官姓名查找
        li_si_opinions = memory_repository.find_by_interviewer("李四")
        wang_wu_opinions = memory_repository.find_by_interviewer("王五")
        
        # 验证结果
        assert len(li_si_opinions) == 1
        assert li_si_opinions[0].interviewer_name == "李四"
        
        assert len(wang_wu_opinions) == 1
        assert wang_wu_opinions[0].interviewer_name == "王五"
    
    def test_find_unqualified(self, memory_repository):
        """
        测试查找不合格的面试意见实体
        """
        # 创建合格和不合格的面试意见
        qualified_opinion = InterviewOpinionFactory.create_interview_opinion(
            file_number="1001",
            candidate_name="张三",
            department="技术部",
            interviewer_name="李四",
            interviewer_role="技术面试官",
            opinion="候选人技术能力很强，沟通能力也不错，有丰富的项目经验",
            opinion_type="专业面试1",
            conclusion="A"
        )
        qualified_opinion.add_quality_result(result="合格")
        qualified_opinion.add_consistency_result(result="合格")
        
        unqualified_opinion = InterviewOpinionFactory.create_interview_opinion(
            file_number="1002",
            candidate_name="李四",
            department="技术部",
            interviewer_name="王五",
            interviewer_role="技术面试官",
            opinion="候选人技术能力一般",
            opinion_type="专业面试1",
            conclusion="C"
        )
        unqualified_opinion.add_quality_result(result="不合格")
        unqualified_opinion.add_consistency_result(result="合格")
        
        # 保存实体
        memory_repository.save(qualified_opinion)
        memory_repository.save(unqualified_opinion)
        
        # 查找不合格的面试意见
        unqualified_opinions = memory_repository.find_unqualified()
        
        # 验证结果
        assert len(unqualified_opinions) == 1
        assert unqualified_opinions[0].quality_result == "不合格"