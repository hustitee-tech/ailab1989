import os
import shutil
import uuid
from typing import List, Optional, Dict
from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain_core.messages import HumanMessage, AIMessage

from workflow import app as ingest_app
from agent_graph import app as agent_app
from rag_core import get_vectorstore, add_documents

app = FastAPI(title="LangGraph RAG Backend")

# CORS setup
origins = [
    "http://localhost:5173",  # Vite default
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class SearchResult(BaseModel):
    content: str
    source: str
    score: Optional[float] = None

class ChatRequest(BaseModel):
    message: str
    selected_files: List[str] = []
    history: List[Dict[str, str]] = []

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    filename = file.filename
    file_ext = filename.split(".")[-1].lower()

    if file_ext not in ["pdf", "docx", "txt"]:
        raise HTTPException(status_code=400, detail="Unsupported file type. Allowed: pdf, docx, txt")

    # Generate unique filename to avoid collisions
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not save file: {str(e)}")

    # Trigger Ingestion LangGraph Workflow
    initial_state = {
        "file_path": file_path,
        "filename": unique_filename,
        "file_type": file_ext,
        "status": "started"
    }

    result = ingest_app.invoke(initial_state)

    if result.get("status") == "error":
        raise HTTPException(status_code=500, detail=result.get("error"))

    # Ingest app adds to Chroma, which logic in rag_core also updates BM25 cache

    return {
        "message": "File processed successfully",
        "filename": unique_filename,
        "original_filename": filename,
        "chunks_count": len(result.get("chunks", [])),
        "ids": result.get("ids")
    }

@app.post("/chat")
async def chat(request: ChatRequest):
    # Convert history to LangChain format
    messages = []
    for msg in request.history:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))

    # Add current message
    messages.append(HumanMessage(content=request.message))

    initial_state = {
        "messages": messages,
        "selected_files": request.selected_files,
        "context": "",
        "intent": ""
    }

    try:
        result = agent_app.invoke(initial_state)
        last_message = result["messages"][-1]

        return {
            "response": last_message.content,
            "intent": result.get("intent", "unknown")
        }
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/search", response_model=List[SearchResult])
async def search(q: str = Query(..., description="Search query"), k: int = 4):
    try:
        vectorstore = get_vectorstore()
        results = vectorstore.similarity_search_with_score(q, k=k)

        response = []
        for doc, score in results:
            response.append(SearchResult(
                content=doc.page_content,
                source=doc.metadata.get("source", "Unknown"),
                score=score
            ))
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/documents")
async def list_documents():
    """
    List uploaded files from the disk.
    """
    files = os.listdir(UPLOAD_DIR)
    return {"documents": files}

@app.get("/documents/{filename}")
async def get_document_content(filename: str):
    file_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        text = ""
        if filename.lower().endswith(".pdf"):
            loader = PyPDFLoader(file_path)
            docs = loader.load()
            text = "\n\n".join([doc.page_content for doc in docs])
        elif filename.lower().endswith(".docx"):
            loader = Docx2txtLoader(file_path)
            docs = loader.load()
            text = "\n\n".join([doc.page_content for doc in docs])
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        return {"filename": filename, "content": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
