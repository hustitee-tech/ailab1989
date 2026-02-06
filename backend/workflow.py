from typing import TypedDict, List, Optional
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
from langgraph.graph import StateGraph, END

from rag_core import add_documents

class GraphState(TypedDict):
    file_path: str
    filename: str
    file_type: str
    raw_text: Optional[str]
    chunks: Optional[List[Document]]
    ids: Optional[List[str]]
    status: str
    error: Optional[str]

def extract_content(state: GraphState):
    """
    Extracts text content from the uploaded file based on its type.
    """
    file_path = state["file_path"]
    file_type = state["file_type"]

    print(f"Extracting content from {file_path} ({file_type})")

    try:
        if file_type == "pdf":
            loader = PyPDFLoader(file_path)
            docs = loader.load()
            text = "\n\n".join([doc.page_content for doc in docs])
        elif file_type == "docx":
            loader = Docx2txtLoader(file_path)
            docs = loader.load()
            text = "\n\n".join([doc.page_content for doc in docs])
        elif file_type == "txt":
            # Basic text loader
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
        else:
            return {"status": "error", "error": f"Unsupported file type: {file_type}"}

        return {"raw_text": text, "status": "extracted"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

def chunk_text(state: GraphState):
    """
    Splits the raw text into chunks.
    """
    print("Chunking text...")
    text = state.get("raw_text")
    if not text:
        return {"status": "error", "error": "No text to chunk"}

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
    )

    # Create documents with metadata
    chunks = text_splitter.create_documents(
        [text],
        metadatas=[{"source": state["filename"], "file_path": state["file_path"]}]
    )

    return {"chunks": chunks, "status": "chunked"}

def index_documents(state: GraphState):
    """
    Embeds and indexes the chunks into ChromaDB.
    """
    print("Indexing documents...")
    chunks = state.get("chunks")
    if not chunks:
        return {"status": "error", "error": "No chunks to index"}

    try:
        ids = add_documents(chunks)
        return {"ids": ids, "status": "indexed"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

# Define the graph
workflow = StateGraph(GraphState)

# Add nodes
workflow.add_node("extract_content", extract_content)
workflow.add_node("chunk_text", chunk_text)
workflow.add_node("index_documents", index_documents)

# Set entry point
workflow.set_entry_point("extract_content")

# Add edges
workflow.add_edge("extract_content", "chunk_text")
workflow.add_edge("chunk_text", "index_documents")
workflow.add_edge("index_documents", END)

# Compile
app = workflow.compile()
