import os
from typing import TypedDict, List, Annotated, Any
import operator
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from rag_core import get_retriever, get_vectorstore
from langchain_core.documents import Document

# Define State
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    selected_files: List[str]
    context: str
    intent: str

def get_llm():
    """
    Lazy init of LLM to avoid crash on startup if key is missing.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        # Fallback for demo/startup without crashing, though calls will fail or we can mock
        print("WARNING: GOOGLE_API_KEY not found. Calls to Gemini will fail.")
        # We set a dummy key to pass Pydantic validation
        os.environ["GOOGLE_API_KEY"] = "dummy_key"

    return ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0)

def classify_input(state: AgentState):
    """
    Classifies the user input into: 'chat', 'rag', or 'long_context'.
    """
    llm = get_llm()
    messages = state["messages"]
    last_message = messages[-1].content
    selected_files = state.get("selected_files", [])

    if not selected_files:
        return {"intent": "chat"}

    # Prompt for classification
    system_prompt = (
        "You are an intelligent router. Classify the user's intent based on the message and selected files.\n"
        "Available files: " + ", ".join(selected_files) + "\n"
        "Categories:\n"
        "1. 'chat': General conversation, greetings, or questions NOT related to the content of the files.\n"
        "2. 'rag': Questions asking for specific information, facts, or summaries FROM the files.\n"
        "3. 'long_context': Requests to summarize the ENTIRE document, analyze the WHOLE style, or operations requiring reading the full text of a file.\n\n"
        "Output ONLY the category name."
    )

    try:
        response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=last_message)])
        intent = response.content.strip().lower()
    except Exception as e:
        print(f"Error classifying intent: {e}")
        intent = "rag" # Fallback

    if intent not in ["chat", "rag", "long_context"]:
        intent = "rag"

    print(f"Intent classified as: {intent}")
    return {"intent": intent}

def retrieve_rag(state: AgentState):
    """
    Hybrid search for RAG.
    """
    print("Executing RAG retrieval...")
    query = state["messages"][-1].content
    selected_files = state["selected_files"]

    retriever = get_retriever(selected_files=selected_files)
    docs = retriever.invoke(query)

    context_text = "\n\n".join([f"Source: {doc.metadata.get('source')}\nContent: {doc.page_content}" for doc in docs])
    return {"context": context_text}

def retrieve_full_context(state: AgentState):
    """
    Retrieves full content of selected files.
    """
    print("Retrieving full context...")
    selected_files = state["selected_files"]
    context_text = ""

    from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader

    for filename in selected_files:
        file_path = os.path.join("uploads", filename)
        try:
            text = ""
            if filename.lower().endswith(".pdf"):
                loader = PyPDFLoader(file_path)
                docs = loader.load()
                text = "\n".join([d.page_content for d in docs])
            elif filename.lower().endswith(".docx"):
                loader = Docx2txtLoader(file_path)
                docs = loader.load()
                text = "\n".join([d.page_content for d in docs])
            else:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()

            context_text += f"\n\n--- Document: {filename} ---\n{text}"
        except Exception as e:
            print(f"Error reading {filename}: {e}")

    if len(context_text) > 100000:
        context_text = context_text[:100000] + "...(truncated)"

    return {"context": context_text}

def generate_response(state: AgentState):
    """
    Generates the final response using Gemini.
    """
    llm = get_llm()
    intent = state["intent"]
    context = state.get("context", "")
    messages = state["messages"]

    if intent == "chat":
        prompt = messages
    else:
        system_prompt = (
            "You are a helpful assistant. Use the provided context to answer the user's question.\n"
            "If the answer is not in the context, say you don't know.\n"
            "Cite sources if possible.\n\n"
            f"Context:\n{context}"
        )
        prompt = [SystemMessage(content=system_prompt)] + messages

    try:
        response = llm.invoke(prompt)
        return {"messages": [response]}
    except Exception as e:
        return {"messages": [AIMessage(content=f"Error interacting with Gemini API: {str(e)}. Please check your GOOGLE_API_KEY.")]}

# Build Graph
workflow = StateGraph(AgentState)

workflow.add_node("classify", classify_input)
workflow.add_node("retrieve_rag", retrieve_rag)
workflow.add_node("retrieve_full", retrieve_full_context)
workflow.add_node("generate", generate_response)

workflow.set_entry_point("classify")

def route_step(state: AgentState):
    return state["intent"]

workflow.add_conditional_edges(
    "classify",
    route_step,
    {
        "chat": "generate",
        "rag": "retrieve_rag",
        "long_context": "retrieve_full"
    }
)

workflow.add_edge("retrieve_rag", "generate")
workflow.add_edge("retrieve_full", "generate")
workflow.add_edge("generate", END)

app = workflow.compile()
