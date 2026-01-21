"""
Hybrid entity extraction using spaCy NER and LLM-based extraction.
"""
import re
import time
from typing import List, Dict, Set, Tuple, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import spacy
from collections import defaultdict
from rate_limit_handler import invoke_with_retry


# Try to load spaCy model, fallback to None if not available
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Warning: spaCy model 'en_core_web_sm' not found. Install with: python -m spacy download en_core_web_sm")
    nlp = None


# Domain-specific entity types for autism research
DOMAIN_ENTITY_TYPES = [
    "Symptom",
    "Treatment",
    "Diagnosis",
    "Condition",
    "ResearchFinding",
    "Therapy",
    "Intervention",
    "Behavior",
    "CognitiveTrait",
    "GeneticFactor",
    "EnvironmentalFactor",
    "Biomarker",
    "Assessment",
    "ScreeningTool"
]


def extract_entities_spacy(text: str) -> List[Dict[str, any]]:
    """
    Extract common entities using spaCy NER.
    Returns list of entities with: {name, type, start, end}
    """
    if nlp is None:
        return []
    
    entities = []
    doc = nlp(text)
    
    for ent in doc.ents:
        entities.append({
            "name": ent.text.strip(),
            "type": ent.label_,
            "start": ent.start_char,
            "end": ent.end_char,
            "source": "spacy"
        })
    
    return entities


def extract_entities_llm(text: str, model: ChatOpenAI, chunk_size: int = 2000) -> List[Dict[str, any]]:
    """
    Extract domain-specific entities using LLM.
    Splits text into chunks if too long.
    """
    # Split text into manageable chunks
    chunks = []
    if len(text) > chunk_size:
        # Split by sentences to avoid breaking entities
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
    
    all_entities = []
    
    prompt_template = ChatPromptTemplate.from_template("""
Extract entities from this autism research text. Return ONLY a JSON array.

Text: {text}

Find entities like: symptoms, treatments, conditions, assessments, therapies.

Return format (JSON array only, no other text):
[
  {{"name": "entity name here", "type": "Symptom"}},
  {{"name": "another entity", "type": "Treatment"}}
]

Valid types: Symptom, Treatment, Diagnosis, Condition, ResearchFinding, Therapy, Intervention, Behavior, CognitiveTrait, GeneticFactor, EnvironmentalFactor, Biomarker, Assessment, ScreeningTool, Other

Return the JSON array now:
""")
    
    for chunk_idx, chunk in enumerate(chunks, 1):
        try:
            if len(chunks) > 1:
                print(f"    Processing entity chunk {chunk_idx}/{len(chunks)} ({len(chunk)} chars)...", end=" ", flush=True)
            prompt = prompt_template.format(text=chunk[:chunk_size])
            chunk_start = time.time()
            # ChatOpenAI expects messages format, so we convert the prompt to messages
            messages = [("human", prompt)]
            # Use rate limit handler with automatic retry
            response = invoke_with_retry(model, messages, max_retries=5, context="entity extraction")
            chunk_time = time.time() - chunk_start
            
            # Debug: Print first 200 chars of response to see what LLM returned
            response_preview = response[:200].replace('\n', ' ')
            if len(chunks) > 1:
                print(f"done ({chunk_time:.1f}s) - Response: {response_preview}...")
            
            # Try to extract JSON from response - multiple patterns
            import json
            entities_found = False
            
            # Pattern 1: Look for JSON array directly
            json_match = re.search(r'\[.*?\]', response, re.DOTALL)
            if json_match:
                try:
                    entities = json.loads(json_match.group())
                    if isinstance(entities, list):
                        for entity in entities:
                            if isinstance(entity, dict) and "name" in entity and "type" in entity:
                                all_entities.append({
                                    "name": entity["name"].strip(),
                                    "type": entity["type"],
                                    "source": "llm"
                                })
                                entities_found = True
                except (json.JSONDecodeError, TypeError) as e:
                    pass
            
            # Pattern 2: Look for JSON wrapped in markdown code blocks
            if not entities_found:
                code_block_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response, re.DOTALL)
                if code_block_match:
                    try:
                        entities = json.loads(code_block_match.group(1))
                        if isinstance(entities, list):
                            for entity in entities:
                                if isinstance(entity, dict) and "name" in entity and "type" in entity:
                                    all_entities.append({
                                        "name": entity["name"].strip(),
                                        "type": entity["type"],
                                        "source": "llm"
                                    })
                                    entities_found = True
                    except (json.JSONDecodeError, TypeError) as e:
                        pass
            
            # Pattern 3: Try to parse the entire response as JSON
            if not entities_found:
                try:
                    entities = json.loads(response.strip())
                    if isinstance(entities, list):
                        for entity in entities:
                            if isinstance(entity, dict) and "name" in entity and "type" in entity:
                                all_entities.append({
                                    "name": entity["name"].strip(),
                                    "type": entity["type"],
                                    "source": "llm"
                                })
                                entities_found = True
                except (json.JSONDecodeError, TypeError):
                    pass
            
            # Debug: If no entities found, log the response
            if not entities_found:
                if len(chunks) == 1:
                    print(f"    [DEBUG] LLM response (first 500 chars): {response[:500]}")
                else:
                    print(f"    [DEBUG] Chunk {chunk_idx} LLM response (first 300 chars): {response[:300]}")
        except Exception as e:
            print(f"Error extracting entities with LLM: {e}")
            continue
    
    return all_entities


def extract_entities_hybrid(text: str, model: ChatOpenAI) -> List[Dict[str, any]]:
    """
    Hybrid entity extraction combining spaCy NER and LLM extraction.
    Merges results and deduplicates.
    """
    # Extract with both methods
    print(f"    [spaCy] Extracting entities with spaCy...", end=" ", flush=True)
    spacy_start = time.time()
    spacy_entities = extract_entities_spacy(text)
    spacy_time = time.time() - spacy_start
    print(f"found {len(spacy_entities)} entities ({spacy_time:.1f}s)")
    
    print(f"    [LLM] Extracting entities with LLM...", end=" ", flush=True)
    llm_start = time.time()
    try:
        llm_entities = extract_entities_llm(text, model)
        llm_time = time.time() - llm_start
        print(f"found {len(llm_entities)} entities ({llm_time:.1f}s)")
    except Exception as e:
        llm_time = time.time() - llm_start
        print(f"FAILED after {llm_time:.1f}s: {e}")
        llm_entities = []  # Continue with just spaCy entities
    
    # Merge entities
    all_entities = spacy_entities + llm_entities
    
    # Deduplicate by name (case-insensitive) and merge types
    entity_map: Dict[str, Dict] = {}
    
    for entity in all_entities:
        name_lower = entity["name"].lower()
        if name_lower not in entity_map:
            entity_map[name_lower] = {
                "name": entity["name"],
                "type": entity["type"],
                "sources": [entity.get("source", "unknown")]
            }
        else:
            # Merge types if different
            if entity["type"] != entity_map[name_lower]["type"]:
                # Prefer domain-specific types
                if entity["type"] in DOMAIN_ENTITY_TYPES:
                    entity_map[name_lower]["type"] = entity["type"]
            # Track sources
            if entity.get("source") not in entity_map[name_lower]["sources"]:
                entity_map[name_lower]["sources"].append(entity.get("source", "unknown"))
    
    # Convert back to list
    merged_entities = []
    for entity_data in entity_map.values():
        merged_entities.append({
            "name": entity_data["name"],
            "type": entity_data["type"],
            "sources": entity_data["sources"]
        })
    
    return merged_entities


def normalize_entity_name(name: str) -> str:
    """Normalize entity name for consistent matching."""
    # Remove extra whitespace, convert to lowercase for matching
    return " ".join(name.split()).lower()


def group_entities_by_type(entities: List[Dict]) -> Dict[str, List[Dict]]:
    """Group entities by their type."""
    grouped = defaultdict(list)
    for entity in entities:
        grouped[entity["type"]].append(entity)
    return dict(grouped)


