document.addEventListener("DOMContentLoaded", () => {
    // DOM elements
    const configHeader = document.getElementById("config-header");
    const configToggle = document.getElementById("config-toggle");
    const configBody = document.getElementById("config-body");
    const configStatus = document.getElementById("config-status");
    const configError = document.getElementById("config-error");
    const configSave = document.getElementById("config-save");
    const deepseekKey = document.getElementById("deepseek-key");
    const embeddingProvider = document.getElementById("embedding-provider");
    const embeddingModel = document.getElementById("embedding-model");
    const embeddingKey = document.getElementById("embedding-key");

    const uploadZone = document.getElementById("upload-zone");
    const fileInput = document.getElementById("file-input");
    const uploadProgress = document.getElementById("upload-progress");
    const docList = document.getElementById("doc-list");
    const docsCount = document.getElementById("docs-count");

    const chatMessages = document.getElementById("chat-messages");
    const chatEmpty = document.getElementById("chat-empty");
    const chatInput = document.getElementById("chat-input");
    const chatSend = document.getElementById("chat-send");

    const toastContainer = document.getElementById("toast-container");

    let configured = false;

    // ---- Init ----
    checkConfigStatus();

    // ---- Config toggle ----
    configHeader.addEventListener("click", (e) => {
        if (e.target === configSave || e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
        configBody.classList.toggle("collapsed");
        configToggle.classList.toggle("collapsed");
    });

    // ---- Config save ----
    configSave.addEventListener("click", async () => {
        const payload = {
            deepseek_api_key: deepseekKey.value.trim(),
            embedding_provider: embeddingProvider.value,
            embedding_model: embeddingModel.value.trim() || undefined,
            embedding_api_key: embeddingKey.value.trim(),
        };

        if (!payload.deepseek_api_key || !payload.embedding_api_key) {
            showConfigError("请填写所有API密钥");
            return;
        }

        configSave.disabled = true;
        configSave.textContent = "验证中...";
        hideConfigError();

        try {
            const res = await fetch("/api/configure", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (res.ok) {
                configured = true;
                updateConfigUI();
                configBody.classList.add("collapsed");
                configToggle.classList.add("collapsed");
                showToast("配置保存成功", "success");
                loadDocuments();
            } else {
                showConfigError(data.error || "配置失败");
            }
        } catch (e) {
            showConfigError("网络错误，请重试");
        } finally {
            configSave.disabled = false;
            configSave.textContent = "保存配置";
        }
    });

    // ---- Upload ----
    uploadZone.addEventListener("click", () => {
        if (!configured) return;
        fileInput.click();
    });

    uploadZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        uploadZone.classList.add("drag-over");
    });

    uploadZone.addEventListener("dragleave", () => {
        uploadZone.classList.remove("drag-over");
    });

    uploadZone.addEventListener("drop", (e) => {
        e.preventDefault();
        uploadZone.classList.remove("drag-over");
        if (!configured) return;
        const file = e.dataTransfer.files[0];
        if (file) uploadFile(file);
    });

    fileInput.addEventListener("change", () => {
        const file = fileInput.files[0];
        if (file) uploadFile(file);
        fileInput.value = "";
    });

    async function uploadFile(file) {
        const ext = "." + file.name.split(".").pop().toLowerCase();
        if (![".txt", ".pdf", ".docx"].includes(ext)) {
            showToast(`不支持的文件类型: ${ext}`, "error");
            return;
        }
        if (file.size > 16 * 1024 * 1024) {
            showToast("文件大小超过 16MB 限制", "error");
            return;
        }

        uploadZone.classList.add("hidden");
        uploadProgress.classList.remove("hidden");

        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch("/api/upload", {
                method: "POST",
                body: formData,
            });
            const data = await res.json();
            if (res.ok) {
                showToast(`文档 "${data.filename}" 上传成功 (${data.chunk_count} 个片段)`, "success");
                loadDocuments();
            } else {
                showToast(data.error || "上传失败", "error");
            }
        } catch (e) {
            showToast("网络错误，上传失败", "error");
        } finally {
            uploadZone.classList.remove("hidden");
            uploadProgress.classList.add("hidden");
        }
    }

    // ---- Documents ----
    async function loadDocuments() {
        try {
            const res = await fetch("/api/documents");
            const data = await res.json();
            if (res.ok) {
                renderDocList(data.documents);
            }
        } catch (e) {
            // silent
        }
    }

    function renderDocList(docs) {
        docsCount.textContent = `${docs.length} 个文档`;
        if (docs.length === 0) {
            docList.innerHTML = "";
            return;
        }
        docList.innerHTML = docs.map(d => `
            <div class="doc-item">
                <span class="doc-name">${escapeHtml(d.filename)}</span>
                <span class="doc-chunks">${d.chunk_count} 个片段</span>
                <button class="btn-delete" data-id="${d.doc_id}">删除</button>
            </div>
        `).join("");

        docList.querySelectorAll(".btn-delete").forEach(btn => {
            btn.addEventListener("click", async () => {
                const docId = btn.dataset.id;
                try {
                    const res = await fetch(`/api/documents/${docId}`, { method: "DELETE" });
                    if (res.ok) {
                        showToast("文档已删除", "success");
                        loadDocuments();
                    }
                } catch (e) {
                    showToast("删除失败", "error");
                }
            });
        });
    }

    // ---- Chat ----
    chatSend.addEventListener("click", sendQuery);
    chatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendQuery();
        }
    });

    async function sendQuery() {
        const question = chatInput.value.trim();
        if (!question) return;
        if (!configured) {
            showToast("请先配置API密钥", "error");
            return;
        }

        chatInput.value = "";
        chatInput.disabled = true;
        chatSend.disabled = true;

        // Show question
        hideChatEmpty();
        appendMessage("question", question);

        // Loading placeholder
        const loadingEl = appendMessage("answer", "");
        loadingEl.innerHTML = '<div class="spinner"></div>';

        try {
            const res = await fetch("/api/query", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question }),
            });
            const data = await res.json();
            loadingEl.remove();

            if (res.ok) {
                appendMessage("answer", data.answer, data.sources);
            } else {
                appendMessage("error", data.error || "查询失败");
            }
        } catch (e) {
            loadingEl.remove();
            appendMessage("error", "网络错误，查询失败");
        } finally {
            chatInput.disabled = false;
            chatSend.disabled = false;
            chatInput.focus();
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    }

    function hideChatEmpty() {
        if (chatEmpty) chatEmpty.classList.add("hidden");
    }

    function appendMessage(type, text, sources) {
        const div = document.createElement("div");
        div.className = `chat-bubble ${type}`;

        if (type === "question") {
            div.innerHTML = `<div class="bubble-label">Q</div>${escapeHtml(text)}`;
        } else if (type === "answer") {
            let html = `<div class="bubble-label">A</div>${escapeHtml(text)}`;
            if (sources && sources.length > 0) {
                html += '<div class="sources">来源: ';
                html += sources.map((s, i) =>
                    `<span class="source-item">[${i + 1}] ${escapeHtml(s.filename)} (片段${s.chunk_index + 1}) — 相似度: ${(1 - s.distance).toFixed(2)}</span>`
                ).join("");
                html += '</div>';
            }
            div.innerHTML = html;
        } else if (type === "error") {
            div.textContent = text;
        }

        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return div;
    }

    // ---- Helpers ----
    async function checkConfigStatus() {
        try {
            const res = await fetch("/api/config-status");
            const data = await res.json();
            configured = data.configured;
            updateConfigUI();
            if (configured) {
                configBody.classList.add("collapsed");
                configToggle.classList.add("collapsed");
                // Restore provider selection display
                if (data.embedding_provider) {
                    embeddingProvider.value = data.embedding_provider;
                }
                loadDocuments();
            }
        } catch (e) {
            // silent
        }
    }

    function updateConfigUI() {
        if (configured) {
            configStatus.textContent = "已配置";
            configStatus.classList.add("configured");
        } else {
            configStatus.textContent = "未配置";
            configStatus.classList.remove("configured");
        }
    }

    function showConfigError(msg) {
        configError.textContent = msg;
        configError.classList.add("visible");
    }

    function hideConfigError() {
        configError.classList.remove("visible");
    }

    function showToast(msg, type) {
        const toast = document.createElement("div");
        toast.className = `toast ${type}`;
        toast.textContent = msg;
        toastContainer.appendChild(toast);
        setTimeout(() => {
            toast.remove();
        }, 4000);
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }
});
