import sys
import os
import pandas as pd

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from service.quality_checker import QualityChecker
from service.consistency_checker import ConsistencyChecker

# 创建测试数据
test_data = {
    '面试意见': [
        '候选人技术能力很强，沟通能力也不错，但是缺乏项目经验',
        '候选人表现优秀，技术扎实，沟通流畅',
        '候选人技术能力一般，学习能力不足，团队协作能力差',
        '候选人虽然经验不足，但是学习能力很强，潜力很大'
    ]
}

test_df = pd.DataFrame(test_data)

print("测试负向关键词个数统计功能")
print("=" * 50)

# 测试质量检核中的负向关键词统计
print("1. 测试质量检核中的负向关键词统计:")
print("=" * 50)

quality_checker = QualityChecker()
quality_result = quality_checker.check_quality(test_df, '面试意见')

print("质量检核结果:")
print(quality_result[['面试意见', '负向关键词', '负向关键词个数']])

print("\n2. 测试一致性检查中的负向关键词统计:")
print("=" * 50)

# 测试一致性检查中的负向关键词统计
consistency_test_data = {
    '面试意见': [
        '候选人技术能力很强，沟通能力也不错，但是缺乏项目经验',
        '候选人表现优秀，技术扎实，沟通流畅',
        '候选人技术能力一般，学习能力不足，团队协作能力差'
    ],
    '结论': ['优秀', '优秀', '不合格']
}

consistency_test_df = pd.DataFrame(consistency_test_data)

consistency_checker = ConsistencyChecker()
consistency_result = consistency_checker.check_consistency(consistency_test_df, '面试意见', '结论')

print("一致性检查结果:")
print(consistency_result[['面试意见', '结论', '一致性检查结果', '一致性评价', '1-负向关键词', '1-负向关键词个数']])

print("\n测试完成！")
