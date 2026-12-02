
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from docx import Document
from pypdf import PdfReader


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

POLICY_DIR = PROJECT_ROOT / "documents" / "policies"
VECTOR_DIR = PROJECT_ROOT / "vector_store" / "policy_chroma"

COLLECTION_NAME = "philips_policies"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


def extract_pdf(path):
    """Extract text from PDF pages."""
    reader = PdfReader(str(path))
    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            pages.append({
                "text": text,
                "page": page_number
            })

    return pages


def extract_docx(path):
    """Extract paragraphs and tables from DOCX."""
    document = Document(str(path))

    text_parts = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            text_parts.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            text_parts.append(
                " | ".join(cell.text.strip() for cell in row.cells)
            )

    full_text = "\n".join(text_parts)

    return [{"text": full_text, "page": 1}]


def extract_text_file(path):
    """Extract text from TXT or Markdown."""
    text = path.read_text(
        encoding="utf-8",
        errors="ignore"
    )

    return [{"text": text, "page": 1}]


def extract_document(path):
    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf(path)

    if extension == ".docx":
        return extract_docx(path)

    if extension in [".txt", ".md"]:
        return extract_text_file(path)

    print(f"Skipping unsupported file: {path.name}")
    return []


def split_text(text):
    """Split text into overlapping chunks."""
    chunks = []

    text = " ".join(text.split())

    start = 0

    while start < len(text):
        end = start + CHUNK_SIZE

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks


def main():
    if not POLICY_DIR.exists():
        print(f"Policy folder not found: {POLICY_DIR}")
        return

    files = []

    for extension in ["*.pdf", "*.docx", "*.txt", "*.md"]:
        files.extend(POLICY_DIR.rglob(extension))

    if not files:
        print("No supported policy documents found.")
        return

    print(f"Found {len(files)} policy documents.")

    embedding_function = DefaultEmbeddingFunction()

    client = chromadb.PersistentClient(
        path=str(VECTOR_DIR)
    )

    # Rebuild the collection to avoid duplicate chunks
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function,
        metadata={"description": "Philips policy documents"}
    )

    all_ids = []
    all_documents = []
    all_metadata = []

    chunk_counter = 0

    for file_path in files:
        print(f"Processing: {file_path.name}")

        pages = extract_document(file_path)

        for page_data in pages:
            chunks = split_text(page_data["text"])

            for chunk in chunks:
                chunk_counter += 1

                all_ids.append(f"policy_chunk_{chunk_counter}")

                all_documents.append(chunk)

                all_metadata.append({
                    "source": file_path.name,
                    "page": page_data["page"],
                    "chunk": chunk_counter
                })

    # Add chunks in batches
    batch_size = 100

    for start in range(0, len(all_ids), batch_size):
        end = start + batch_size

        collection.add(
            ids=all_ids[start:end],
            documents=all_documents[start:end],
            metadatas=all_metadata[start:end]
        )

    print("\nPolicy ingestion completed.")
    print(f"Documents processed: {len(files)}")
    print(f"Text chunks stored: {len(all_ids)}")
    print(f"Vector database: {VECTOR_DIR}")


if __name__ == "__main__":
    main()
