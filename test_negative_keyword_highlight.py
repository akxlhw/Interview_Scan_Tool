import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from service.quality_checker import QualityChecker
from service.consistency_checker import ConsistencyChecker
import pandas as pd

# 测试质量检核的负向关键词标红功能
def test_quality_checker():
    print("测试质量检核的负向关键词标红功能...")
    
    # 创建测试数据
    test_data = {
        "应聘档案编号": ["1001", "1002"],
        "候选人姓名": ["张三", "李四"],
        "招聘部门": ["技术部", "市场部"],
        "面试意见": [
            "该候选人技术能力差，沟通能力弱，不符合岗位要求。",
            "该候选人表现一般，缺乏相关经验，学习能力不足。"
        ]
    }
    
    df = pd.DataFrame(test_data)
    checker = QualityChecker()
    results = checker.check_quality(df)
    
    print("质量检核结果：")
    print(results)
    print("\n")

# 测试一致性检查的负向关键词标红功能
def test_consistency_checker():
    print("测试一致性检查的负向关键词标红功能...")
    
    # 创建测试数据
    test_data = {
        "应聘档案编号": ["1001", "1002"],
        "候选人姓名": ["张三", "李四"],
        "招聘部门": ["技术部", "市场部"],
        "专业面试1-综合评价意见": [
            "该候选人技术能力差，沟通能力弱。",
            "该候选人表现优秀，技术能力强。"
        ],
        "专业面试1-综合评价结论": ["不合格", "合格"],
        "专业面试2-综合评价意见": [
            "该候选人技术能力不足，学习能力差。",
            "该候选人沟通能力强，团队协作能力好。"
        ],
        "专业面试2-综合评价结论": ["不合格", "合格"],
        "业务主管面试-综合评价意见": [
            "该候选人不符合岗位要求，缺乏相关经验。",
            "该候选人表现突出，符合岗位要求。"
        ],
        "业务主管面试-综合评价结论": ["不合格", "合格"]
    }
    
    df = pd.DataFrame(test_data)
    checker = ConsistencyChecker()
    results = checker.check_consistency(df)
    
    print("一致性检查结果：")
    print(results)
    print("\n")

if __name__ == "__main__":
    test_quality_checker()
    test_consistency_checker()
    print("测试完成！")
