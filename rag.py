from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from dotenv import load_dotenv

load_dotenv()

DOCUMENTS_DIR = Path(__file__).parent / "documents"

DOCUMENTS_DIR.mkdir(exist_ok=True)

vector_store: InMemoryVectorStore | None = None


def index_documents():

    global vector_store

    documents = []

    # Step 1: Load all PDFs
    for pdf_path in sorted(DOCUMENTS_DIR.glob("*.pdf")):

        loader = PyPDFLoader(str(pdf_path))

        pages = loader.load()

        documents.extend(pages)

    if not documents:
        return "No PDF documents found."

    # Step 2: Split documents
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(documents)

    chunks = [
        chunk for chunk in chunks
        if chunk.page_content.strip()
    ]

    if not chunks:
        return "No readable text found."

    # Step 3: Generate embeddings and store
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001"
    )

    vector_store = InMemoryVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings
    )

    return f"Successfully indexed {len(chunks)} chunks."


def retrieve_documents(query: str):

    if vector_store is None:
        return {
            "error": "No documents indexed. Run /index first."
        }

    # Step 4: Similarity search
    results = vector_store.similarity_search(
        query,
        k=4
    )

    # Step 5: Return content and source metadata
    return [
        {
            "content": doc.page_content,
            "source": Path(doc.metadata["source"]).name,
            "page": doc.metadata.get("page", 0) + 1
        }
        for doc in results
    ]