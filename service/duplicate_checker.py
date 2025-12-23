import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import re
from .config_manager import ConfigManager

class DuplicateChecker:
    @staticmethod
    def check_duplicates(data: pd.DataFrame, model, progress_callback=None):
        # 使用ConfigManager获取列定义
        data_columns = ConfigManager.get_data_columns()
        required_columns = data_columns['required']
        
        # 检查必要的列是否存在
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            raise ValueError(
                f"导入的Excel缺少必要列：{', '.join(missing_columns)}\n\n" +
                f"正确模板列名：{', '.join(required_columns)}"
            )
        
        # 保留所有列，不再强制选择特定列
        # data = data[columns]
        
        # 拆分所有面试意见
        def preprocess(text):
            if pd.isna(text):
                return ""
            # 去除空白、统一标点为英文逗号
            text = str(text).replace("，", ",").replace("。", ".")
            text = re.sub(r"\s+", "", text)
            return text
        
        records = []
        for idx, row in data.iterrows():
            # 使用ConfigManager获取意见列与面试官列的映射关系
            for col_opinion, col_officer in data_columns['officer_columns_map'].items():
                try:
                    if pd.notna(row[col_opinion]):
                        # 记录面试官角色
                        officer_role = col_officer.replace("面试官", "角色")
                        records.append({
                            "应聘档案编号": row["应聘档案编号"],
                            "候选人姓名": row["候选人姓名"],
                            "招聘部门": row["招聘部门"],
                            "面试官姓名": row[col_officer] if pd.notna(row[col_officer]) else "未知面试官",
                            "面试官角色": officer_role,
                            "面试意见": row[col_opinion],
                            "面试意见_预处理": preprocess(row[col_opinion])
                        })
                except Exception as e:
                    # 处理单个记录的错误，不影响整体处理
                    continue
        
        # 确保records不为空
        if not records:
            return {"self_copy": None, "other_copy": None}
        
        df = pd.DataFrame(records)
        embeddings = model.encode(df["面试意见"].tolist())
        sim_matrix = cosine_similarity(embeddings)
        
        # 查重逻辑：相似度>0.95 或 有长度>=20的完全相同片段
        def all_long_common_substrings(s1, s2, min_len=20):
            m, n = len(s1), len(s2)
            dp = [[0]*(n+1) for _ in range(m+1)]
            commons = set()
            for i in range(m):
                for j in range(n):
                    if s1[i] == s2[j]:
                        dp[i+1][j+1] = dp[i][j]+1
                        if dp[i+1][j+1] >= min_len:
                            commons.add(s1[i-dp[i+1][j+1]+1:i+1])
            commons = list(commons)
            commons.sort(key=len, reverse=True)
            filtered = []
            for c in commons:
                if not any(c in f and c != f for f in filtered):
                    filtered.append(c)
            return filtered
        
        results_self = []  # 面试官拷贝自己对不同应聘人的意见
        results_other = [] # 面试官拷贝其他面试官意见（同一候选人，后序面试官拷贝前序面试官）
        total_pairs = len(df) * (len(df) - 1) // 2 if len(df) > 1 else 1
        checked = 0
        
        # 只对同一面试官-不同候选人、同一候选人-不同面试官做对比
        # 1. 同一面试官，不同候选人
        try:
            grouped_by_officer = df.groupby("面试官姓名")
        except KeyError:
            # 如果面试官姓名列有问题，返回空结果
            return {"self_copy": None, "other_copy": None}
        for officer, group in grouped_by_officer:
            if len(group) < 2:
                continue
            for i in range(len(group)):
                for j in range(i+1, len(group)):
                    idx_i = group.index[i]
                    idx_j = group.index[j]
                    if df.loc[idx_i, "候选人姓名"] == df.loc[idx_j, "候选人姓名"]:
                        continue  # 跳过同一候选人
                    sim_percent = int(round(sim_matrix[idx_i, idx_j] * 100))
                    is_similar = sim_percent >= 95
                    commons = all_long_common_substrings(df.loc[idx_i]["面试意见_预处理"], df.loc[idx_j]["面试意见_预处理"])
                    total_common_len = sum(len(c) for c in commons)
                    len1 = len(df.loc[idx_i]["面试意见_预处理"])
                    len2 = len(df.loc[idx_j]["面试意见_预处理"])
                    common_ratio1 = total_common_len / len1 if len1 > 0 else 0
                    common_ratio2 = total_common_len / len2 if len2 > 0 else 0
                    common_ratio_percent = int(round(max(common_ratio1, common_ratio2) * 100))
                    commons_str = ", ".join(commons)
                    has_common = common_ratio_percent >= 50
                    if is_similar or has_common:
                        results_self.append({
                            "面试官": officer,
                            "候选人1": df.loc[idx_i]["候选人姓名"],
                            "面试意见1": df.loc[idx_i]["面试意见"],
                            "候选人2": df.loc[idx_j]["候选人姓名"],
                            "面试意见2": df.loc[idx_j]["面试意见"],
                            "相似度": f"{sim_percent}%",
                            "完全相同片段占比": f"{common_ratio_percent}%",
                            "完全相同片段内容": commons_str
                        })
        # 2. 同一候选人，不同面试官
        grouped_by_candidate = df.groupby("候选人姓名")
        for candidate, group in grouped_by_candidate:
            if len(group) < 2:
                continue
            for i in range(len(group)):
                for j in range(i+1, len(group)):
                    idx_i = group.index[i]
                    idx_j = group.index[j]
                    if df.loc[idx_i, "面试官姓名"] == df.loc[idx_j, "面试官姓名"]:
                        continue  # 跳过同一面试官
                    sim_percent = int(round(sim_matrix[idx_i, idx_j] * 100))
                    is_similar = sim_percent >= 95
                    commons = all_long_common_substrings(df.loc[idx_i]["面试意见_预处理"], df.loc[idx_j]["面试意见_预处理"])
                    total_common_len = sum(len(c) for c in commons)
                    len1 = len(df.loc[idx_i]["面试意见_预处理"])
                    len2 = len(df.loc[idx_j]["面试意见_预处理"])
                    common_ratio1 = total_common_len / len1 if len1 > 0 else 0
                    common_ratio2 = total_common_len / len2 if len2 > 0 else 0
                    common_ratio_percent = int(round(max(common_ratio1, common_ratio2) * 100))
                    commons_str = ", ".join(commons)
                    has_common = common_ratio_percent >= 50
                    if is_similar or has_common:
                        results_other.append({
                            "候选人": candidate,
                            "前序面试官": df.loc[idx_i]["面试官姓名"],
                            "前序面试官角色": df.loc[idx_i]["面试官角色"] if "面试官角色" in df.columns else "",
                            "前序面试意见": df.loc[idx_i]["面试意见"],
                            "后序面试官": df.loc[idx_j]["面试官姓名"],
                            "后序面试官角色": df.loc[idx_j]["面试官角色"] if "面试官角色" in df.columns else "",
                            "后序面试意见": df.loc[idx_j]["面试意见"],
                            "相似度": f"{sim_percent}%",
                            "完全相同片段占比": f"{common_ratio_percent}%",
                            "完全相同片段内容": commons_str
                        })
                checked += 1
                if progress_callback and checked % 100 == 0:
                    progress_callback(checked, total_pairs)
        if progress_callback:
            progress_callback(total_pairs, total_pairs)
        return {"self_copy": pd.DataFrame(results_self), "other_copy": pd.DataFrame(results_other)}