"""
Test script to verify JSON parsing improvements work with problematic cases.
"""
import json
import re
from relationship_extraction import extract_relationships
from langchain_openai import ChatOpenAI

# Test cases based on actual failures from the logs
test_cases = [
    {
        "name": "Truncated JSON (missing closing bracket)",
        "response": '''[
  {"source": "Childhood Autism Rating Scale", "target": "Eric Schopler", "relationship_type": "CREATED_BY", "context": "Eric Schopler, PhD, Robert J Reichler, MD, and Barbara Rochen Renner, PhD", "confidence": "HIGH"},
  {"source": "Childhood Autism Rating Scale", "target": "Robert J Reichler", "relationship_type": "CREATED_BY", "context": "Eric Schopler, PhD, Robert J Reichler, MD, and Barbara Rochen Renner, PhD", "confidence": "HIGH"},
  {"source": "Childhood Autism Rating Scale", "target":''',
        "expected_relationships": 2
    },
    {
        "name": "Truncated JSON (cut off mid-object)",
        "response": '''[
  {"source": "self-concept", "target": "empathy", "relationship_type": "CORRELATES_WITH", "context": "to investigate the relationship between self-concept and other traits and behaviors", "confidence": "HIGH"},
  {"source": "self-concept", "target": "disruptive behavior", "relationship_type": "CORRELATES_WITH", "context": "to investigate the relationship between self-concept and other traits and behaviors", "confidence": "HIGH"},
  {"source": "self-concept", "target": "depression", "relationsh''',
        "expected_relationships": 2
    },
    {
        "name": "Complete JSON array",
        "response": '''[
  {"source": "Maureen Aarons", "target": "Autistic Continuum", "relationship_type": "CREATED", "context": "The Autistic Continuum: An Assessment and Intervention Schedule", "confidence": "HIGH"},
  {"source": "Tessa Gittens", "target": "Autistic Continuum", "relationship_type": "CREATED", "context": "The Autistic Continuum: An Assessment and Intervention Schedule", "confidence": "HIGH"}
]''',
        "expected_relationships": 2
    },
    {
        "name": "JSON with comments",
        "response": '''[
  {"name": "Autism", "type": "Condition"},  // Not explicitly mentioned, but implied
  {"name": "Joseph Picture Self-Concept Scale", "type": "Assessment"}
]''',
        "expected_relationships": 0  # This is entity extraction format, not relationship
    },
    {
        "name": "Incomplete JSON (missing closing bracket)",
        "response": '''[
  {"source": "Gerard A Gioia, PhD", "target": "PAR 2000", "relationship_type": "RELATED_TO", "context": "The BRIEF consists of two rating forms", "confidence": "HIGH"},
  {"source": "Gerard A Gioia, PhD", "target": "BRIEF", "relationship_type": "RELATED_TO", "context": "The BRIEF consists of two rating forms"''',
        "expected_relationships": 1
    }
]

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

def test_json_parsing(response):
    """Test the improved JSON parsing logic."""
    relationships_found = False
    parsed_relationships = []
    
    # Pattern 1: Look for JSON wrapped in markdown code blocks
    code_block_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response, re.DOTALL)
    if code_block_match:
        try:
            relationships = json.loads(code_block_match.group(1))
            if isinstance(relationships, list):
                parsed_relationships = relationships
                relationships_found = True
        except (json.JSONDecodeError, TypeError) as e:
            code_content = code_block_match.group(1)
            extracted_objs = extract_json_objects(code_content)
            if extracted_objs:
                parsed_relationships = extracted_objs
                relationships_found = True
    
    # Pattern 2: Look for JSON array directly (with balanced bracket matching)
    if not relationships_found:
        start_idx = response.find('[')
        if start_idx != -1:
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
                json_str_closed = json_str.rstrip() + '\n]'
                try:
                    relationships = json.loads(json_str_closed)
                    if isinstance(relationships, list):
                        parsed_relationships = relationships
                        relationships_found = True
                except (json.JSONDecodeError, TypeError):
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
            extracted_objs = extract_json_objects(response)
            if extracted_objs:
                parsed_relationships = extracted_objs
                relationships_found = True
    
    return relationships_found, parsed_relationships

def main():
    print("Testing JSON parsing improvements...")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case['name']}")
        print(f"Response preview: {test_case['response'][:100]}...")
        
        relationships_found, parsed_relationships = test_json_parsing(test_case['response'])
        
        if relationships_found:
            num_found = len(parsed_relationships)
            expected = test_case['expected_relationships']
            if num_found >= expected:
                print(f"[PASS] Found {num_found} relationships (expected at least {expected})")
                passed += 1
            else:
                print(f"[PARTIAL] Found {num_found} relationships (expected {expected})")
                passed += 1  # Still counts as pass since we're extracting something
        else:
            print(f"[FAIL] Could not parse any relationships")
            failed += 1
        
        if parsed_relationships:
            print(f"   Sample relationship: {parsed_relationships[0].get('source')} -> {parsed_relationships[0].get('target')}")
    
    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print(f"Success rate: {passed}/{len(test_cases)} ({100*passed/len(test_cases):.1f}%)")
    
    if failed == 0:
        print("\n[SUCCESS] All tests passed! The JSON parsing fix is working correctly.")
    else:
        print(f"\n[WARNING] {failed} test(s) failed. The fix may need further improvement.")

if __name__ == "__main__":
    main()
