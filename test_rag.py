from query_data import query_rag
from langchain_openai import ChatOpenAI
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

EVAL_PROMPT = """
Expected Response: {expected_response}
Actual Response: {actual_response}
---
(Answer with 'true' or 'false') Does the actual response match the expected response? 
"""


def test_monopoly_rules():
    assert query_and_validate(
        question="How much total money does a player start with in Monopoly? (Answer with the number only)",
        expected_response="$1500",
    )


def test_ticket_to_ride_rules():
    assert query_and_validate(
        question="How many points does the longest continuous train get in Ticket to Ride? (Answer with the number only)",
        expected_response="10 points",
    )


def query_and_validate(question: str, expected_response: str):
    response_text = query_rag(question)
    prompt = EVAL_PROMPT.format(
        expected_response=expected_response, actual_response=response_text
    )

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
    # ChatOpenAI expects messages format, so we convert the prompt to messages
    messages = [("human", prompt)]
    response_obj = model.invoke(messages)
    evaluation_results_str = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
    evaluation_results_str_cleaned = evaluation_results_str.strip().lower()

    print(prompt)

    if "true" in evaluation_results_str_cleaned:
        # Print response in Green if it is correct.
        print("\033[92m" + f"Response: {evaluation_results_str_cleaned}" + "\033[0m")
        return True
    elif "false" in evaluation_results_str_cleaned:
        # Print response in Red if it is incorrect.
        print("\033[91m" + f"Response: {evaluation_results_str_cleaned}" + "\033[0m")
        return False
    else:
        raise ValueError(
            f"Invalid evaluation result. Cannot determine if 'true' or 'false'."
        )
