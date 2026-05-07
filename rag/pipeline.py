import os
import uuid

from rag.document import load_document
from rag.splitter import RecursiveCharacterTextSplitter
from rag.embeddings import EmbeddingProvider
from rag.llm import DeepSeekLLM
from rag.store import VectorStore

BATCH_SIZE = 25


class RAGPipeline:
    def __init__(self, store: VectorStore):
        self.store = store
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=150
        )

    def ingest(self, filepath: str, filename: str,
               embedding_provider: EmbeddingProvider) -> dict:
        text = load_document(filepath)
        chunks = self.splitter.split(text)
        if not chunks:
            raise ValueError("No text extracted from document")

        all_embeddings = []
        for i in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[i:i + BATCH_SIZE]
            embeddings = embedding_provider.embed(batch)
            all_embeddings.extend(embeddings)

        doc_id = str(uuid.uuid4())
        metadata = {"doc_id": doc_id, "filename": filename}
        self.store.add_document(doc_id, chunks, all_embeddings, metadata)

        if os.path.exists(filepath):
            os.remove(filepath)

        return {"doc_id": doc_id, "filename": filename, "chunk_count": len(chunks)}

    def query(self, question: str, embedding_provider: EmbeddingProvider,
              llm: DeepSeekLLM, k: int = 5) -> dict:
        question_embedding = embedding_provider.embed_single(question)
        results = self.store.search(question_embedding, n_results=k)

        context_parts = []
        sources = []
        for r in results:
            meta = r["metadata"]
            src = f"[来源: {meta['filename']}, 片段 {meta['chunk_index'] + 1}]"
            context_parts.append(f"{src}\n{r['text']}")
            sources.append({
                "filename": meta["filename"],
                "chunk_index": meta["chunk_index"],
                "text_preview": r["text"][:200] + "..." if len(r["text"]) > 200 else r["text"],
                "distance": round(r["distance"], 4),
            })

        context = "\n\n---\n\n".join(context_parts)

        system_prompt = (
            "你是一个乐于助人的AI助手。请使用以下检索到的上下文来准确回答用户的问题。"
            "如果上下文不包含足够的信息，请明确说明，然后基于你的知识提供一般性回答。\n\n"
            f"检索到的上下文：\n---\n{context}\n---"
        )

        answer = llm.generate(system_prompt, question)

        return {"answer": answer, "sources": sources}
