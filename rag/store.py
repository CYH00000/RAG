import chromadb
import uuid
from typing import List, Dict


class VectorStore:
    def __init__(self, persist_path: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(path=persist_path)
        self.collection = self.client.get_or_create_collection(
            name="rag_documents",
            metadata={"hnsw:space": "cosine"},
        )

    def add_document(self, doc_id: str, chunks: List[str],
                     embeddings: List[List[float]],
                     metadata: Dict) -> str:
        ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {**metadata, "chunk_index": i, "total_chunks": len(chunks)}
            for i in range(len(chunks))
        ]
        self.collection.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return doc_id

    def search(self, query_embedding: List[float],
               n_results: int = 5) -> List[Dict]:
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
        formatted = []
        if results["ids"] and results["ids"][0]:
            for i, chunk_id in enumerate(results["ids"][0]):
                formatted.append({
                    "id": chunk_id,
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                })
        return formatted

    def delete_document(self, doc_id: str):
        self.collection.delete(where={"doc_id": doc_id})

    def list_documents(self) -> List[Dict]:
        results = self.collection.get(include=["metadatas"])
        seen = {}
        if results.get("metadatas"):
            for meta in results["metadatas"]:
                if meta and meta["doc_id"] not in seen:
                    seen[meta["doc_id"]] = {
                        "doc_id": meta["doc_id"],
                        "filename": meta.get("filename", "unknown"),
                        "chunk_count": meta.get("total_chunks", 0),
                    }
        return list(seen.values())
