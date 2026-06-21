"""ChromaDB 向量记忆存储——记录历史错误类型，避免重复犯错。"""
import chromadb
from chromadb.config import Settings


class CodeReviewMemory:
    """存储和检索历史代码审查中的错误模式。"""

    def __init__(self, collection_name: str = "code_review_errors"):
        self.client = chromadb.PersistentClient(
            path="./.chroma_data",
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_error(self, error_type: str, code_snippet: str, suggestion: str):
        """记录一个已发现的错误类型及其修复建议。"""
        self.collection.add(
            documents=[f"{error_type}: {code_snippet}"],
            metadatas=[{"error_type": error_type, "suggestion": suggestion}],
            ids=[f"{error_type}_{self.collection.count()}"],
        )

    def query_similar_errors(self, code_snippet: str, n_results: int = 3):
        """查询与当前代码相似的历史错误记录。"""
        results = self.collection.query(
            query_texts=[code_snippet],
            n_results=min(n_results, self.collection.count()),
        )
        return [
            {
                "error_type": meta.get("error_type", "unknown"),
                "suggestion": meta.get("suggestion", ""),
                "similarity": dist,
            }
            for meta, dist in zip(results["metadatas"][0], results["distances"][0])
        ] if results["metadatas"] else []
