import os
import torch
from typing import List, Optional, Any
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.callbacks import CallbackManagerForRetrieverRun

PERSIST_DIRECTORY = "./chroma_db"

# Global BM25 retriever
_bm25_retriever: Optional[BM25Retriever] = None
_all_documents_cache: List[Document] = []

# Simple Ensemble Retriever Implementation
class EnsembleRetriever(BaseRetriever):
    retrievers: List[BaseRetriever]
    weights: List[float]
    c: int = 60

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun = None
    ) -> List[Document]:

        # Get results from all retrievers
        all_docs_lists = []
        for retriever in self.retrievers:
            all_docs_lists.append(retriever.invoke(query))

        # RRF
        rrf_score = {}
        for doc_list, weight in zip(all_docs_lists, self.weights):
            for rank, doc in enumerate(doc_list):
                # Use content as key for deduplication (simplistic)
                # Ideally use doc ID but BM25 docs might not match Chroma IDs perfectly if rebuilt differently
                doc_key = doc.page_content
                if doc_key not in rrf_score:
                    rrf_score[doc_key] = {"doc": doc, "score": 0.0}

                rrf_score[doc_key]["score"] += weight * (1 / (rank + self.c))

        # Sort
        sorted_docs = sorted(rrf_score.values(), key=lambda x: x["score"], reverse=True)
        return [item["doc"] for item in sorted_docs]

def get_device():
    return "cuda" if torch.cuda.is_available() else "cpu"

def get_embeddings():
    """
    Initialize HuggingFace embeddings with intfloat/multilingual-e5-small.
    """
    model_name = "intfloat/multilingual-e5-small"
    device = get_device()

    model_kwargs = {'device': device}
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
    return Chroma(
        persist_directory=PERSIST_DIRECTORY,
        embedding_function=embedding_function,
    )

def add_documents(documents: List[Document]):
    """
    Add documents to the vector store and update BM25 index.
    """
    global _bm25_retriever, _all_documents_cache

    vectorstore = get_vectorstore()
    ids = vectorstore.add_documents(documents)

    # Update cache for BM25
    _all_documents_cache.extend(documents)

    # Rebuild BM25 retriever
    if _all_documents_cache:
        _bm25_retriever = BM25Retriever.from_documents(_all_documents_cache)
        # _bm25_retriever.k = 5

    return ids

def get_retriever(selected_files: List[str] = None, k: int = 4):
    """
    Returns a hybrid retriever (Chroma + BM25) filtered by selected_files.
    """
    vectorstore = get_vectorstore()

    # Chroma Retriever with filter
    search_kwargs = {"k": k}
    if selected_files:
        if len(selected_files) == 1:
             search_kwargs["filter"] = {"source": selected_files[0]}
        else:
             search_kwargs["filter"] = {"source": {"$in": selected_files}}

    chroma_retriever = vectorstore.as_retriever(search_kwargs=search_kwargs)

    bm25_ret = None
    if selected_files:
        # Filter docs in memory
        filtered_docs = [
            doc for doc in _all_documents_cache
            if doc.metadata.get("source") in selected_files or doc.metadata.get("filename") in selected_files
        ]
        if filtered_docs:
            bm25_ret = BM25Retriever.from_documents(filtered_docs)
            bm25_ret.k = k
    else:
        # Use global if available
        if _bm25_retriever:
            bm25_ret = _bm25_retriever
            bm25_ret.k = k

    # If we have both, ensemble them
    if bm25_ret:
        ensemble_retriever = EnsembleRetriever(
            retrievers=[chroma_retriever, bm25_ret],
            weights=[0.6, 0.4]
        )
        return ensemble_retriever

    return chroma_retriever
