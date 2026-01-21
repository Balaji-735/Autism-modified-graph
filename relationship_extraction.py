"""
Relationship extraction between entities using LLM.
"""
import re
import json
import time
from typing import List, Dict, Tuple, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from rate_limit_handler import invoke_with_retry


def extract_relationships(
    text: str,
    entities: List[Dict],
    model: ChatOpenAI,
    chunk_size: int = 2000
) -> List[Dict]:
    """
    Extract relationships between entities found in the text.
    
    Args:
        text: The text to analyze
        entities: List of entities found in the text
        model: LLM model for extraction
        chunk_size: Maximum chunk size for processing
    
    Returns:
        List of relationships with: {source, target, relationship_type, context, confidence}
    """
    if len(entities) < 2:
        return []
    
    # Create entity lookup for quick reference
    entity_names = [e["name"] for e in entities]
    entity_types = {e["name"]: e["type"] for e in entities}
    
    # Split text into chunks if needed
    chunks = []
    if len(text) > chunk_size:
        sentences = re.split(r'(?<=[.!?])\s+', text)
        current_chunk = ""
        for sentence in sentences:
            if len(current_chunk) + len(sentence) < chunk_size:
                current_chunk += sentence + " "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + " "
        if current_chunk:
            chunks.append(current_chunk.strip())
    else:
        chunks = [text]
    
    all_relationships = []
    
    prompt_template = ChatPromptTemplate.from_template("""
Find relationships between entities in this text. Return ONLY a JSON array.

Text: {text}

Entities: {entities_list}

Find relationships like: treats, causes, associated with, part of, etc.

Return format (JSON array only, no other text):
[
  {{"source": "entity1", "target": "entity2", "relationship_type": "TREATS", "context": "sentence", "confidence": "HIGH"}}
]

Valid relationship types: RELATED_TO, TREATS, CAUSES, ASSOCIATED_WITH, MENTIONED_IN, PART_OF, INDICATES, DIAGNOSES, PREVENTS, IMPROVES, CORRELATES_WITH

Return the JSON array now:
""")
    
    for chunk_idx, chunk in enumerate(chunks, 1):
        # Find entities that appear in this chunk
        chunk_entities = [e for e in entities if e["name"].lower() in chunk.lower()]
        
        if len(chunk_entities) < 2:
            continue
        
        entities_list = "\n".join([f"- {e['name']} ({e['type']})" for e in chunk_entities])
        
        try:
            if len(chunks) > 1:
                print(f"    Processing relationship chunk {chunk_idx}/{len(chunks)} ({len(chunk)} chars, {len(chunk_entities)} entities)...", end=" ", flush=True)
            
            prompt = prompt_template.format(
                text=chunk[:chunk_size],
                entities_list=entities_list
            )
            
            # Add timeout for relationship extraction
            rel_start = time.time()
            # ChatOpenAI expects messages format, so we convert the prompt to messages
            messages = [("human", prompt)]
            # Use rate limit handler with automatic retry
            response = invoke_with_retry(model, messages, max_retries=5, context="relationship extraction")
            rel_time = time.time() - rel_start
            
            # Debug: Show response preview
            response_preview = response[:200].replace('\n', ' ')
            if len(chunks) > 1:
                print(f"done ({rel_time:.1f}s) - Response: {response_preview}...")
            
            # Log warning if extraction is slow, but continue processing
            if rel_time > 30:
                print(f"    [WARN] Relationship extraction took {rel_time:.1f}s (slow but continuing)")
            
            relationships_found = False
            parsed_relationships = []
            
            def extract_json_objects(text):
                """Extract individual JSON objects from text, even if array is incomplete."""
                objects = []
                # Find all { ... } patterns that look like JSON objects
                brace_count = 0
                start_idx = -1
                
                for i, char in enumerate(text):
                    if char == '{':
                        if brace_count == 0:
                            start_idx = i
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0 and start_idx != -1:
                            obj_str = text[start_idx:i+1]
                            try:
                                obj = json.loads(obj_str)
                                if isinstance(obj, dict) and "source" in obj and "target" in obj:
                                    objects.append(obj)
                            except (json.JSONDecodeError, TypeError):
                                # Try to fix common issues
                                obj_str_fixed = re.sub(r',\s*}', '}', obj_str)
                                obj_str_fixed = re.sub(r',\s*]', ']', obj_str_fixed)
                                try:
                                    obj = json.loads(obj_str_fixed)
                                    if isinstance(obj, dict) and "source" in obj and "target" in obj:
                                        objects.append(obj)
                                except (json.JSONDecodeError, TypeError):
                                    pass
                            start_idx = -1
                return objects
            
            # Pattern 1: Look for JSON wrapped in markdown code blocks (most reliable)
            code_block_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response, re.DOTALL)
            if code_block_match:
                try:
                    relationships = json.loads(code_block_match.group(1))
                    if isinstance(relationships, list):
                        parsed_relationships = relationships
                        relationships_found = True
                except (json.JSONDecodeError, TypeError) as e:
                    # Try extracting individual objects from code block
                    code_content = code_block_match.group(1)
                    extracted_objs = extract_json_objects(code_content)
                    if extracted_objs:
                        parsed_relationships = extracted_objs
                        relationships_found = True
            
            # Pattern 2: Look for JSON array directly (with balanced bracket matching)
            if not relationships_found:
                start_idx = response.find('[')
                if start_idx != -1:
                    # Try to find the matching closing bracket
                    bracket_count = 0
                    end_idx = start_idx
                    for i in range(start_idx, len(response)):
                        if response[i] == '[':
                            bracket_count += 1
                        elif response[i] == ']':
                            bracket_count -= 1
                            if bracket_count == 0:
                                end_idx = i + 1
                                break
                    
                    if end_idx > start_idx and bracket_count == 0:
                        # Complete array found
                        json_str = response[start_idx:end_idx]
                        try:
                            relationships = json.loads(json_str)
                            if isinstance(relationships, list):
                                parsed_relationships = relationships
                                relationships_found = True
                        except (json.JSONDecodeError, TypeError) as e:
                            # Try to fix common JSON issues
                            json_str_fixed = re.sub(r',\s*\]', ']', json_str)
                            json_str_fixed = re.sub(r',\s*\}', '}', json_str_fixed)
                            json_str_fixed = re.sub(r'//.*', '', json_str_fixed)  # Remove comments
                            try:
                                relationships = json.loads(json_str_fixed)
                                if isinstance(relationships, list):
                                    parsed_relationships = relationships
                                    relationships_found = True
                            except (json.JSONDecodeError, TypeError):
                                pass
                    elif bracket_count > 0:
                        # Incomplete array - try to extract individual objects
                        json_str = response[start_idx:]
                        # Try to close the array
                        json_str_closed = json_str.rstrip() + '\n]'
                        try:
                            relationships = json.loads(json_str_closed)
                            if isinstance(relationships, list):
                                parsed_relationships = relationships
                                relationships_found = True
                        except (json.JSONDecodeError, TypeError):
                            # Extract individual objects from incomplete JSON
                            extracted_objs = extract_json_objects(json_str)
                            if extracted_objs:
                                parsed_relationships = extracted_objs
                                relationships_found = True
            
            # Pattern 3: Try to parse the entire response as JSON
            if not relationships_found:
                try:
                    relationships = json.loads(response.strip())
                    if isinstance(relationships, list):
                        parsed_relationships = relationships
                        relationships_found = True
                except (json.JSONDecodeError, TypeError):
                    # Last resort: try to extract individual objects
                    extracted_objs = extract_json_objects(response)
                    if extracted_objs:
                        parsed_relationships = extracted_objs
                        relationships_found = True
            
            # Process parsed relationships and match with entities
            if parsed_relationships:
                entity_names_lower = {e["name"].lower(): e for e in entities}
                entity_names_set = set(entity_names_lower.keys())
                
                for rel in parsed_relationships:
                    if not isinstance(rel, dict) or not all(key in rel for key in ["source", "target", "relationship_type"]):
                        continue
                    
                    source_name = rel["source"].strip()
                    target_name = rel["target"].strip()
                    
                    # Try exact match first (case-insensitive)
                    source_entity = entity_names_lower.get(source_name.lower())
                    target_entity = entity_names_lower.get(target_name.lower())
                    
                    # If exact match fails, try partial/substring matching
                    if not source_entity:
                        source_entity = next(
                            (e for e in entities if source_name.lower() in e["name"].lower() or e["name"].lower() in source_name.lower()),
                            None
                        )
                    if not target_entity:
                        target_entity = next(
                            (e for e in entities if target_name.lower() in e["name"].lower() or e["name"].lower() in target_name.lower()),
                            None
                        )
                    
                    if source_entity and target_entity:
                        all_relationships.append({
                            "source": source_entity["name"],
                            "target": target_entity["name"],
                            "source_type": source_entity["type"],
                            "target_type": target_entity["type"],
                            "relationship_type": rel.get("relationship_type", "RELATED_TO"),
                            "context": rel.get("context", ""),
                            "confidence": rel.get("confidence", "MEDIUM")
                        })
                    else:
                        # Debug: Log why relationship was filtered out
                        missing = []
                        if not source_entity:
                            missing.append(f"source '{source_name}'")
                        if not target_entity:
                            missing.append(f"target '{target_name}'")
                        if len(chunks) == 1:  # Only log for single-chunk cases to avoid spam
                            print(f"    [DEBUG] Filtered relationship: {source_name} -> {target_name} (missing: {', '.join(missing)})")
            
            # Debug: If no relationships parsed from JSON, log the response
            if not relationships_found and len(chunks) == 1:
                print(f"    [DEBUG] Relationship LLM response (first 500 chars): {response[:500]}")
                print(f"    [DEBUG] Could not parse JSON from response")
                # Try to show where JSON might be malformed
                if '[' in response:
                    json_start = response.find('[')
                    json_preview = response[json_start:min(json_start+300, len(response))]
                    print(f"    [DEBUG] JSON preview: {json_preview}...")
                    # Count brackets to see if incomplete
                    bracket_count = response[json_start:].count('[') - response[json_start:].count(']')
                    if bracket_count > 0:
                        print(f"    [DEBUG] JSON appears incomplete (missing {bracket_count} closing brackets)")
                
        except Exception as e:
            print(f"    [ERROR] Error extracting relationships: {e}")
            continue
    
    # Deduplicate relationships
    seen = set()
    unique_relationships = []
    for rel in all_relationships:
        key = (rel["source"].lower(), rel["target"].lower(), rel["relationship_type"])
        if key not in seen:
            seen.add(key)
            unique_relationships.append(rel)
    
    return unique_relationships


def extract_relationships_batch(
    text_chunks: List[Tuple[str, List[Dict]]],
    model: ChatOpenAI
) -> List[Dict]:
    """
    Extract relationships from multiple text chunks with their entities.
    
    Args:
        text_chunks: List of (text, entities) tuples
        model: LLM model for extraction
    
    Returns:
        Combined list of all relationships
    """
    all_relationships = []
    
    for text, entities in text_chunks:
        relationships = extract_relationships(text, entities, model)
        all_relationships.extend(relationships)
    
    # Final deduplication across chunks
    seen = set()
    unique_relationships = []
    for rel in all_relationships:
        key = (rel["source"].lower(), rel["target"].lower(), rel["relationship_type"])
        if key not in seen:
            seen.add(key)
            unique_relationships.append(rel)
    
    return unique_relationships



