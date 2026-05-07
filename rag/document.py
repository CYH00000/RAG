from pathlib import Path


def load_document(filepath: str) -> str:
    ext = Path(filepath).suffix.lower()
    if ext == ".txt":
        return _load_txt(filepath)
    elif ext == ".pdf":
        return _load_pdf(filepath)
    elif ext == ".docx":
        return _load_docx(filepath)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _load_txt(filepath: str) -> str:
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _load_pdf(filepath: str) -> str:
    import pypdf
    reader = pypdf.PdfReader(filepath)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            pages.append(f"[Page {i + 1}]\n{text}")
    return "\n\n".join(pages)


def _load_docx(filepath: str) -> str:
    from docx import Document as DocxDocument
    doc = DocxDocument(filepath)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)
