import argparse
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
import os
from dotenv import load_dotenv

from get_embedding_function import get_embedding_function

# Load environment variables from .env file
load_dotenv()

CHROMA_PATH = "chroma"

PROMPT_TEMPLATE = """
Answer the question based only on the following context:

{context}

---

Answer the question based on the above context: {question}
"""


def main():
    # Prepare the DB once at startup.
    embedding_function = get_embedding_function()
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)

    # Load API key from .env file
    api_key = os.getenv("CEREBRAS_API_KEY")
    api_base = os.getenv("CEREBRAS_API_BASE", "https://api.cerebras.ai/v1")
    if not api_key or api_key == "your-cerebras-api-key-here":
        raise ValueError("CEREBRAS_API_KEY must be set in .env file. Please add your API key to the .env file.")
    model = ChatOpenAI(
        model="llama-3.3-70b",
        temperature=0.0,
        api_key=api_key,
        base_url=api_base,
        max_tokens=4096
    )

    print("Interactive RAG Query System. Type 'quit' or 'exit' to stop.")

    while True:
        query_text = input("Enter your question: ").strip()
        if query_text.lower() in ['quit', 'exit']:
            print("Exiting...")
            break
        if not query_text:
            continue
        response_text = query_rag(query_text, db, model)
        print(f"\n{response_text}")


def query_rag(query_text: str, db, model):
    # Search the DB.
    results = db.similarity_search_with_score(query_text, k=5)

    context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
    prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
    prompt = prompt_template.format(context=context_text, question=query_text)

    # ChatOpenAI expects messages format, so we convert the prompt to messages
    messages = [("human", prompt)]
    response_obj = model.invoke(messages)
    response_text = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)

    return response_text


if __name__ == "__main__":
    main()
