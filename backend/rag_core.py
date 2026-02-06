import os
import torch
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

PERSIST_DIRECTORY = "./chroma_db"

def get_device():
    return "cuda" if torch.cuda.is_available() else "cpu"

def get_embeddings():
    """
    Initialize HuggingFace embeddings with intfloat/multilingual-e5-small.
    """
    model_name = "intfloat/multilingual-e5-small"
    device = get_device()
    print(f"Using device: {device} for embeddings")

    model_kwargs = {'device': device}
    # E5 models perform better with normalized embeddings
    encode_kwargs = {'normalize_embeddings': True}

    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs
    )

def get_vectorstore():
    """
    Get or create the Chroma vector store.
    """
    embedding_function = get_embeddings()

    # Chroma will automatically load from disk if persistence directory exists
    vectorstore = Chroma(
        persist_directory=PERSIST_DIRECTORY,
        embedding_function=embedding_function,
    )
    return vectorstore

def add_documents(documents):
    """
    Add documents to the vector store.
    """
    vectorstore = get_vectorstore()
    ids = vectorstore.add_documents(documents)
    return ids
