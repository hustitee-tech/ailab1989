import os
import shutil
import uuid
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader

from workflow import app as graph_app
from rag_core import get_vectorstore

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

    # Trigger LangGraph Workflow
    initial_state = {
        "file_path": file_path,
        "filename": unique_filename, # Use unique filename for consistency in DB metadata
        "file_type": file_ext,
        "status": "started"
    }

    result = graph_app.invoke(initial_state)

    if result.get("status") == "error":
        raise HTTPException(status_code=500, detail=result.get("error"))

    return {
        "message": "File processed successfully",
        "filename": unique_filename,
        "original_filename": filename,
        "chunks_count": len(result.get("chunks", [])),
        "ids": result.get("ids")
    }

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
