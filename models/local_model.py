from sentence_transformers import SentenceTransformer
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LocalEmbeddingModel:
    def __init__(self, model_path):
        # model_path 必须为本地模型目录，如 'models/bge-large-zh-v1.5'
        # 使用本地路径加载模型，避免网络请求
        try:
            self.model = SentenceTransformer(model_path)
            logger.info(f"成功加载模型: {model_path}")
        except Exception as e:
            logger.error(f"加载模型时出错: {e}")
            raise

    def encode(self, texts):
        try:
            return self.model.encode(texts, show_progress_bar=True)
        except Exception as e:
            logger.error(f"编码文本时出错: {e}")
            # 尝试不带show_progress_bar参数
            return self.model.encode(texts)