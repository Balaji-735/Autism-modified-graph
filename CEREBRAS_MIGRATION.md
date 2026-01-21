# Migration to Cerebras Llama-3.3-70b

## Changes Made

All code has been migrated from Groq API (ChatGroq) to Cerebras API (ChatOpenAI with custom base URL).

### Updated Files:
1. **populate_graph.py** - Main graph population script
2. **entity_extraction.py** - Entity extraction using LLM
3. **relationship_extraction.py** - Relationship extraction using LLM
4. **graph_rag.py** - Graph RAG query system
5. **api_server.py** - FastAPI server
6. **rate_limit_handler.py** - Rate limit handling
7. **query_data.py** - Query script
8. **test_rag.py** - Test script
9. **test_json_parsing.py** - JSON parsing test
10. **requirements.txt** - Updated dependencies

### Environment Variables:
- **OLD**: `GROQ_API_KEY`
- **NEW**: `CEREBRAS_API_KEY` (required)
- **NEW**: `CEREBRAS_API_BASE` (optional, defaults to `https://api.cerebras.ai/v1`)
- **NEW**: `BASE_MODEL_NAME` (optional, defaults to `llama-3.3-70b`)

### Model Configuration:
- Default model changed from `llama-3.1-8b-instant` to `llama-3.3-70b`
- Using `langchain_openai.ChatOpenAI` with custom `base_url` for Cerebras API compatibility

## Setup Instructions

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables:**
   
   **For Windows PowerShell:**
   ```powershell
   $env:CEREBRAS_API_KEY="your-api-key-here"
   $env:CEREBRAS_API_BASE="https://api.cerebras.ai/v1"  # Optional
   $env:BASE_MODEL_NAME="llama-3.3-70b"  # Optional
   ```
   
   **For Windows Command Prompt (CMD):**
   ```cmd
   set CEREBRAS_API_KEY=your-api-key-here
   set CEREBRAS_API_BASE=https://api.cerebras.ai/v1
   set BASE_MODEL_NAME=llama-3.3-70b
   ```
   
   **For Linux/Mac (Bash):**
   ```bash
   export CEREBRAS_API_KEY="your-api-key-here"
   export CEREBRAS_API_BASE="https://api.cerebras.ai/v1"  # Optional
   export BASE_MODEL_NAME="llama-3.3-70b"  # Optional
   ```
   
   **Note:** Environment variables set this way are only available in the current terminal session. To make them permanent:
   - **Windows:** Use System Properties > Environment Variables, or set them in your user profile
   - **Linux/Mac:** Add to `~/.bashrc` or `~/.zshrc`

3. **Verify API endpoint:**
   - The default base URL is `https://api.cerebras.ai/v1`
   - If your Cerebras API uses a different endpoint, set `CEREBRAS_API_BASE` accordingly
   - Check Cerebras documentation for the correct endpoint URL

## Can Llama-3.3-70b Handle All Chunks?

### Context Window Capacity

**Llama-3.3-70b** supports up to **128,000 tokens** of context (input + output combined) on paid tiers. This is significantly larger than many models but smaller than Grok 4's 256K tokens.

### Comparison with Grok:

| Feature | Grok (Previous) | Llama-3.3-70b (Cerebras) |
|---------|------------------|---------------------------|
| Max Context | ~256K tokens | 128K tokens |
| Model Size | Various | 70B parameters |
| Speed | Fast | Very fast (~2,100 tokens/sec) |
| Quality | Good | Excellent for extraction tasks |

### Will It Handle All Chunks?

**Yes, with some considerations:**

1. **For documents within 128K tokens:**
   - ✅ Can process entire documents in one pass
   - ✅ Better entity/relationship extraction quality (70B model)
   - ✅ Faster inference speed

2. **For documents exceeding 128K tokens:**
   - ⚠️ Still need chunking strategy
   - ✅ Can process larger chunks (up to 128K vs previous smaller limits)
   - ✅ Better handling of cross-chunk relationships with overlap

3. **Practical Recommendations:**
   - Use chunk sizes of 20-50K tokens with overlap (200-500 tokens)
   - The current code already implements chunking with overlap
   - The 70B model should provide better extraction quality than smaller models

### Advantages of Llama-3.3-70b:

1. **Better Extraction Quality:**
   - 70B parameters provide better understanding of complex relationships
   - Better at following JSON extraction instructions
   - More consistent entity type classification

2. **Faster Processing:**
   - Cerebras inference is optimized for speed
   - Can process chunks faster, reducing overall time

3. **Long Context Support:**
   - 128K token context allows processing larger chunks
   - Reduces the number of chunks needed
   - Better context preservation across chunk boundaries

### Potential Limitations:

1. **Context Window:**
   - 128K is large but not infinite
   - Very large documents (>500K tokens) still need chunking
   - Quality may degrade near the 128K limit

2. **Output Limits:**
   - Some API tiers may limit output tokens
   - Current code sets `max_tokens=4096` which should be sufficient for extraction

3. **Cost:**
   - 70B model may have higher API costs than smaller models
   - Consider your usage patterns and budget

## Testing

After migration, test with:

```bash
# Test entity extraction
python -c "from entity_extraction import extract_entities_hybrid; from langchain_openai import ChatOpenAI; import os; model = ChatOpenAI(model='llama-3.3-70b', api_key=os.getenv('CEREBRAS_API_KEY'), base_url=os.getenv('CEREBRAS_API_BASE', 'https://api.cerebras.ai/v1')); print(extract_entities_hybrid('Autism is a neurodevelopmental condition.', model))"

# Test graph population
python populate_graph.py
```

## Troubleshooting

1. **Import errors:**
   - Ensure `langchain-openai` is installed: `pip install langchain-openai`

2. **API connection errors:**
   - Verify `CEREBRAS_API_KEY` is set correctly
   - Check if `CEREBRAS_API_BASE` needs to be different
   - Verify API endpoint URL with Cerebras documentation

3. **Rate limits:**
   - The `rate_limit_handler.py` still handles rate limits automatically
   - Adjust retry logic if needed for Cerebras-specific rate limits

4. **Model not found:**
   - Verify the model name `llama-3.3-70b` is correct for your Cerebras API
   - Some APIs may use different naming (e.g., `llama-3-3-70b` or `llama_3_3_70b`)

## Next Steps

1. Install dependencies: `pip install -r requirements.txt`
2. Set `CEREBRAS_API_KEY` environment variable
3. Test with a small document first
4. Monitor extraction quality and adjust chunk sizes if needed
5. Consider increasing chunk overlap if cross-chunk relationships are missed
