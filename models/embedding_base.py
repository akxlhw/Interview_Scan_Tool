import yaml
from models.local_model import LocalEmbeddingModel
from models.api_model import APIEmbeddingModel

class EmbeddingModel:
    def encode(self, texts):
        raise NotImplementedError

def get_embedding_model():
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    if config["mode"] == "local":
        return LocalEmbeddingModel(config["model_path"])
    elif config["mode"] == "api":
        return APIEmbeddingModel(config["api_url"])
    else:
        raise ValueError("未知模型模式") 