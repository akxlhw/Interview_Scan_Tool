import requests
import numpy as np

class APIEmbeddingModel:
    def __init__(self, api_url):
        self.api_url = api_url

    def encode(self, texts):
        resp = requests.post(self.api_url, json={"texts": texts})
        return np.array(resp.json()["embeddings"]) 