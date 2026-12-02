
from pathlib import Path
import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# ChromaDB storage directory
VECTOR_DB_PATH = PROJECT_ROOT / "vector_store" / "policy_chroma"

# Collection created during policy ingestion
COLLECTION_NAME = "philips_policies"


def retrieve_policy_chunks(question: str, top_k: int = 3):
    """
    Retrieve the most relevant policy chunks for a user question.

    Args:
        question: User's policy-related question.
        top_k: Number of relevant chunks to retrieve.

    Returns:
        A list of dictionaries containing policy text and source metadata.
    """

    # Connect to the existing persistent vector database
    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_PATH)
    )

    # Use the same embedding function used during ingestion
    embedding_function = DefaultEmbeddingFunction()

    # Load the existing policy collection
    collection = client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function
    )

    # Search for semantically relevant chunks
    results = collection.query(
        query_texts=[question],
        n_results=top_k
    )

    retrieved_chunks = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    # Combine retrieved text with its source information
    for document, metadata, distance in zip(
        documents, metadatas, distances
    ):
        retrieved_chunks.append({
            "text": document,
            "source": metadata.get("source", "Unknown source"),
            "page": metadata.get("page"),
            "chunk": metadata.get("chunk"),
            "distance": distance
        })

    return retrieved_chunks


# Test the retrieval module independently
if __name__ == "__main__":

    test_question = (
        "What does the Philips pricing policy say "
        "about product pricing?"
    )

    chunks = retrieve_policy_chunks(test_question)

    print("\nRetrieved Policy Chunks")
    print("=" * 60)

    for index, chunk in enumerate(chunks, start=1):
        print(f"\nChunk {index}")
        print(f"Source: {chunk['source']}")
        print(f"Page: {chunk['page']}")
        print(f"Chunk ID: {chunk['chunk']}")
        print(f"Distance: {chunk['distance']}")
        print(f"Content:\n{chunk['text']}")
        print("-" * 60)
