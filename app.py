import os
import secrets
import logging
from pathlib import Path

from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

from rag.embeddings import EmbeddingProvider
from rag.llm import DeepSeekLLM
from rag.store import VectorStore
from rag.pipeline import RAGPipeline

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", secrets.token_hex(32))
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

store = VectorStore(persist_path="./chroma_db")
pipeline = RAGPipeline(store)

ALLOWED_EXTENSIONS = {".txt", ".pdf", ".docx"}


def _require_config():
    if not session.get("configured"):
        return jsonify({"error": "请先配置API密钥"}), 403
    return None


def _get_embedding_provider():
    return EmbeddingProvider(
        provider=session["embedding_provider"],
        api_key=session["embedding_api_key"],
        model=session.get("embedding_model"),
    )


def _get_llm():
    return DeepSeekLLM(api_key=session["deepseek_api_key"])


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config-status")
def config_status():
    return jsonify({
        "configured": session.get("configured", False),
        "embedding_provider": session.get("embedding_provider", ""),
    })


@app.route("/api/configure", methods=["POST"])
def configure():
    data = request.get_json()
    if not data:
        return jsonify({"error": "无效的JSON数据"}), 400

    deepseek_key = data.get("deepseek_api_key", "").strip()
    provider = data.get("embedding_provider", "").strip()
    embed_model = data.get("embedding_model", "").strip() or None
    embedding_key = data.get("embedding_api_key", "").strip()

    if not all([deepseek_key, provider, embedding_key]):
        return jsonify({"error": "所有字段都是必填的"}), 400
    if provider not in EmbeddingProvider.PROVIDERS:
        return jsonify({"error": f"不支持的向量模型提供商: {provider}"}), 400

    # Validate embedding API key
    try:
        ep = EmbeddingProvider(provider=provider, api_key=embedding_key, model=embed_model)
        ep.embed_single("api key validation test")
        logger.info(f"Embedding API ({provider}) validation passed")
    except Exception as e:
        logger.warning(f"Embedding API validation failed: {e}")
        return jsonify({"error": f"向量模型API验证失败: {str(e)}"}), 400

    # Validate DeepSeek API key
    try:
        llm = DeepSeekLLM(api_key=deepseek_key)
        llm.generate("Reply with just 'OK'.", "test")
        logger.info("DeepSeek API validation passed")
    except Exception as e:
        logger.warning(f"DeepSeek API validation failed: {e}")
        return jsonify({"error": f"DeepSeek API验证失败: {str(e)}"}), 400

    session["deepseek_api_key"] = deepseek_key
    session["embedding_provider"] = provider
    session["embedding_model"] = embed_model
    session["embedding_api_key"] = embedding_key
    session["configured"] = True

    return jsonify({"status": "ok"})


@app.route("/api/upload", methods=["POST"])
def upload():
    err = _require_config()
    if err:
        return err

    if "file" not in request.files:
        return jsonify({"error": "未提供文件"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "未选择文件"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": f"不支持的文件类型: {ext}，仅支持 .txt, .pdf, .docx"}), 400

    import uuid as _uuid
    temp_name = f"{_uuid.uuid4()}_{file.filename}"
    temp_path = UPLOAD_DIR / temp_name
    file.save(str(temp_path))

    try:
        ep = _get_embedding_provider()
        result = pipeline.ingest(
            filepath=str(temp_path),
            filename=file.filename,
            embedding_provider=ep,
        )
        logger.info(f"Document ingested: {file.filename} ({result['chunk_count']} chunks)")
        return jsonify({"status": "ok", **result})
    except Exception as e:
        if temp_path.exists():
            temp_path.unlink()
        logger.error(f"Ingestion failed: {e}")
        return jsonify({"error": f"文档处理失败: {str(e)}"}), 500


@app.route("/api/documents")
def list_documents():
    err = _require_config()
    if err:
        return err
    docs = store.list_documents()
    return jsonify({"documents": docs})


@app.route("/api/documents/<doc_id>", methods=["DELETE"])
def delete_document(doc_id):
    err = _require_config()
    if err:
        return err
    store.delete_document(doc_id)
    logger.info(f"Document deleted: {doc_id}")
    return jsonify({"status": "ok"})


@app.route("/api/query", methods=["POST"])
def query():
    err = _require_config()
    if err:
        return err

    data = request.get_json()
    question = data.get("question", "").strip() if data else ""
    if not question:
        return jsonify({"error": "请输入问题"}), 400

    try:
        ep = _get_embedding_provider()
        llm = _get_llm()
        result = pipeline.query(question, ep, llm)
        logger.info(f"Query answered: {question[:50]}...")
        return jsonify(result)
    except Exception as e:
        logger.error(f"Query failed: {e}")
        return jsonify({"error": f"查询失败: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
