import yaml
import os
from .utils import FileUtils, logger, ErrorHandler

class ConfigManager:
    """
    配置管理类，负责统一加载和管理配置文件
    遵循单一职责原则，集中处理所有配置相关逻辑
    """
    
    # 单例模式实现
    _instance = None
    _initialized = False
    
    def __new__(cls, config_path: str = None):
        if cls._instance is None:
            cls._instance = super(ConfigManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, config_path: str = None):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径，默认使用项目根目录下的config.yaml
        """
        if not self._initialized:
            self.config_path = config_path or os.path.join(
                FileUtils.get_project_root(),
                'config.yaml'
            )
            self.config = self._load_config()
            self._initialized = True
    
    @ErrorHandler.handle_exception
    def _load_config(self) -> dict:
        """
        加载配置文件
        
        Returns:
            配置字典
        """
        return FileUtils.read_yaml_file(self.config_path)
    
    def get(self, key: str, default=None, deep: bool = False):
        """
        获取配置项
        
        Args:
            key: 配置项键名，支持点号分隔的深度访问（如 'quality_checker.threshold'）
            default: 默认值
            deep: 是否支持深度访问
            
        Returns:
            配置值
        """
        if not deep:
            return self.config.get(key, default)
        
        # 支持深度访问
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, default)
            else:
                return default
        return value
    
    @ErrorHandler.handle_exception
    def reload(self):
        """
        重新加载配置文件
        """
        self.config = self._load_config()
        logger.info(f"配置文件已重新加载: {self.config_path}")
    
    def get_config_path(self) -> str:
        """
        获取配置文件路径
        
        Returns:
            配置文件路径
        """
        return self.config_path
    
    def set_config_path(self, config_path: str):
        """
        设置配置文件路径
        
        Args:
            config_path: 新的配置文件路径
        """
        self.config_path = config_path
        self.reload()
    
    @staticmethod
    def get_data_columns() -> dict:
        """
        获取数据列定义，集中管理所有Excel列名
        
        Returns:
            列定义字典
        """
        # 所有必填列
        required = [
            "应聘档案编号",
            "候选人姓名",
            "招聘部门",
            "专业面试1-面试官",
            "专业面试1-综合评价意见",
            "专业面试1-综合评价结论",
            "专业面试2-面试官",
            "专业面试2-综合评价意见",
            "专业面试2-综合评价结论",
            "业务主管面试-面试官",
            "业务主管面试-综合评价意见",
            "业务主管面试-综合评价结论"
        ]
        
        # 所有可能的Excel列名（包括必填列和可能的其他列）
        all_columns = required.copy()
        
        return {
            'all': all_columns,
            'required': required,
            'professional_opinion_columns': [
                "专业面试1-综合评价意见",
                "专业面试2-综合评价意见"
            ],
            'all_opinion_columns': [
                "专业面试1-综合评价意见",
                "专业面试2-综合评价意见",
                "业务主管面试-综合评价意见"
            ],
            'officer_columns_map': {
                "专业面试1-综合评价意见": "专业面试1-面试官",
                "专业面试2-综合评价意见": "专业面试2-面试官",
                "业务主管面试-综合评价意见": "业务主管面试-面试官"
            },
            # 面试结论列
            'interview_conclusion_columns': [
                "专业面试1-综合评价结论",
                "专业面试2-综合评价结论",
                "业务主管面试-综合评价结论"
            ],
            # 面试意见与结论的映射关系
            'opinion_conclusion_map': {
                "专业面试1-综合评价意见": "专业面试1-综合评价结论",
                "专业面试2-综合评价意见": "专业面试2-综合评价结论",
                "业务主管面试-综合评价意见": "业务主管面试-综合评价结论"
            }
        }
    
    def __str__(self) -> str:
        """
        返回配置管理器的字符串表示
        
        Returns:
            配置管理器的字符串表示
        """
        return f"ConfigManager(config_path={self.config_path}, config_keys={list(self.config.keys())})"
