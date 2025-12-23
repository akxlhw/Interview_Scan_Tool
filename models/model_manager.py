import os
from sentence_transformers import SentenceTransformer
import os as _os

class ModelManager:
    @staticmethod
    def check_model_exists(model_path, model_type=None):
        """
        递归检查 models/目录下所有子目录，只要有 config.json 和 pth 或 safetensors 文件即判定为已下载。
        """
        cache_dir = os.path.join("models", os.path.basename(model_path))
        for root, dirs, files in os.walk(cache_dir):
            if "config.json" in files and ("pytorch_model.bin" in files or "model.safetensors" in files):
                return True
        return False

    @staticmethod
    def download_model(model_path, model_type=None, progress_callback=None):
        """
        下载并缓存模型到 models 目录下。若已存在则跳过。
        """
        if progress_callback:
            progress_callback("初始化模型下载...")
        cache_dir = os.path.join("models", os.path.basename(model_path))
        # 只用本地路径加载模型，彻底避免联网
        model = SentenceTransformer(cache_dir)
        if progress_callback:
            progress_callback("加载完成")
        return model 