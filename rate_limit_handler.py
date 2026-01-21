"""
Helper function to handle Cerebras API rate limits with automatic retry.
"""
import time
import re


def invoke_with_retry(model, messages, max_retries=5, context=""):
    """
    Invoke Cerebras model with automatic retry on rate limit errors.
    
    Args:
        model: ChatOpenAI model instance (Cerebras)
        messages: Messages to send to the model
        max_retries: Maximum number of retry attempts
        context: Context string for logging
    
    Returns:
        Response content string
    
    Raises:
        Exception: If all retries fail
    """
    retry_delay = 60  # Start with 60 seconds
    
    for attempt in range(max_retries):
        try:
            response_obj = model.invoke(messages)
            response = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
            return response
        except Exception as e:
            error_str = str(e)
            
            # Check if it's a rate limit error
            is_rate_limit = (
                "429" in error_str or 
                "rate_limit" in error_str.lower() or 
                "Rate limit" in error_str or
                "tokens per day" in error_str.lower() or
                "TPD" in error_str
            )
            
            if is_rate_limit:
                # Wait and retry
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)  # Default exponential backoff
                    
                    wait_match = re.search(r'(\d+)m(\d+\.?\d*)s', error_str)
                    if wait_match:
                        wait_minutes = int(wait_match.group(1))
                        wait_seconds = float(wait_match.group(2))
                        wait_time = wait_minutes * 60 + wait_seconds
                        wait_time = wait_time + 5
                    
                    if "tokens per day" in error_str.lower() or "TPD" in error_str:
                        print(f"\n    [RATE LIMIT] Daily token limit reached. Waiting {wait_time:.0f}s before retry...")
                        print(f"    [INFO] If this persists, the daily limit resets at midnight UTC.")
                    else:
                        print(f"\n    [RATE LIMIT] Rate limit hit. Waiting {wait_time:.0f}s before retry (attempt {attempt + 1}/{max_retries})...")
                    
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"\n    [ERROR] Rate limit exceeded after {max_retries} attempts.")
                    if "tokens per day" in error_str.lower():
                        print(f"    [INFO] Daily token limit reached. Please wait until midnight UTC or upgrade your plan.")
                    raise Exception(f"Rate limit exceeded: {error_str}")
            else:
                # Not a rate limit error, re-raise immediately
                raise
    
    raise Exception("Failed to get response after all retries")
