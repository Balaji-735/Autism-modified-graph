"""
Build Neo4j knowledge graph from PDF documents.
"""
import argparse
import os
from langchain_community.document_loaders import PyPDFDirectoryLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from get_graph_db import get_graph_db, clear_graph
from entity_extraction import extract_entities_hybrid
from relationship_extraction import extract_relationships
from typing import List, Dict
import time
import glob
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

DATA_PATH = "data"
# Cerebras API Configuration - loaded from .env file
CEREBRAS_API_BASE = os.getenv("CEREBRAS_API_BASE", "https://api.cerebras.ai/v1")
BASE_MODEL_NAME = os.getenv("BASE_MODEL_NAME", "llama-3.3-70b")


def load_documents():
    """Load PDF documents from data directory with progress tracking."""
    pdf_files = glob.glob(os.path.join(DATA_PATH, "*.pdf"))
    total_files = len(pdf_files)
    
    if total_files == 0:
        print(f"[WARNING] No PDF files found in {DATA_PATH}/")
        return []
    
    print(f"Found {total_files} PDF files. Loading with progress tracking...")
    print(f"{'='*60}\n")
    
    all_documents = []
    successful = 0
    failed = 0
    
    for i, pdf_path in enumerate(pdf_files, 1):
        filename = os.path.basename(pdf_path)
        print(f"[{i}/{total_files}] Loading: {filename}...", end=" ", flush=True)
        
        try:
            loader = PyPDFLoader(pdf_path)
            load_start = time.time()
            docs = loader.load()
            load_time = time.time() - load_start
            all_documents.extend(docs)
            successful += 1
            print(f"[OK] Loaded {len(docs)} pages ({load_time:.1f}s)")
        except Exception as e:
            failed += 1
            print(f"[FAIL] Failed: {str(e)[:50]}")
            continue
    
    print(f"\n{'='*60}")
    print(f"Loading complete: {successful} successful, {failed} failed")
    print(f"Total document pages loaded: {len(all_documents)}")
    print(f"{'='*60}\n")
    
    return all_documents


def split_documents(documents: List[Document], chunk_size: int = 2000, chunk_overlap: int = 200):
    """
    Split documents into chunks for processing.
    Larger chunks for graph construction to preserve context.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        is_separator_regex=False,
    )
    return text_splitter.split_documents(documents)


def create_entity_node(driver, entity: Dict, source_doc: str, page: int, max_retries: int = 3):
    """Create or update an entity node in Neo4j with retry logic."""
    entity_type = entity.get("type", "Entity")
    entity_name = entity["name"]
    
    # Clean entity name for Neo4j (remove special characters that might cause issues)
    clean_name = entity_name.replace('"', "'").replace('\n', ' ').strip()
    
    query = """
    MERGE (e:Entity {name: $name})
    SET e.type = $type,
        e.last_seen_in = $source_doc,
        e.last_seen_page = $page
    RETURN e
    """
    
    params = {
        "name": clean_name,
        "type": entity_type,
        "source_doc": source_doc,
        "page": page
    }
    
    for attempt in range(max_retries):
        try:
            with driver.session() as session:
                session.run(query, params)
            return  # Success
        except Exception as e:
            if attempt < max_retries - 1:
                import time
                time.sleep(1)  # Wait 1 second before retry
                continue
            else:
                # Last attempt failed, log but don't crash
                print(f"    [WARN] Failed to create entity node '{clean_name}' after {max_retries} attempts: {e}")
                return


def create_relationship(
    driver,
    source_entity: str,
    target_entity: str,
    relationship_type: str,
    context: str,
    confidence: str,
    source_doc: str,
    page: int,
    max_retries: int = 3
):
    """Create a relationship between two entities in Neo4j with retry logic."""
    # Clean entity names
    clean_source = source_entity.replace('"', "'").replace('\n', ' ').strip()
    clean_target = target_entity.replace('"', "'").replace('\n', ' ').strip()
    clean_context = context.replace('"', "'").replace('\n', ' ').strip()[:1000]  # Increased context length to preserve more information
    
    # Map relationship type to Neo4j relationship
    rel_type = relationship_type.upper().replace(" ", "_")
    
    query = f"""
    MATCH (source:Entity {{name: $source_name}})
    MATCH (target:Entity {{name: $target_name}})
    MERGE (source)-[r:{rel_type}]->(target)
    SET r.context = $context,
        r.confidence = $confidence,
        r.source_doc = $source_doc,
        r.source_page = $page,
        r.count = COALESCE(r.count, 0) + 1
    RETURN r
    """
    
    params = {
        "source_name": clean_source,
        "target_name": clean_target,
        "context": clean_context,
        "confidence": confidence,
        "source_doc": source_doc,
        "page": page
    }
    
    for attempt in range(max_retries):
        try:
            with driver.session() as session:
                session.run(query, params)
            return  # Success
        except Exception as e:
            # If relationship type has invalid characters, try generic type
            if "Invalid input" in str(e) or "invalid" in str(e).lower():
                query_generic = """
                MATCH (source:Entity {name: $source_name})
                MATCH (target:Entity {name: $target_name})
                MERGE (source)-[r:RELATED_TO]->(target)
                SET r.relationship_type = $rel_type,
                    r.context = $context,
                    r.confidence = $confidence,
                    r.source_doc = $source_doc,
                    r.source_page = $page,
                    r.count = COALESCE(r.count, 0) + 1
                RETURN r
                """
                try:
                    with driver.session() as session:
                        session.run(query_generic, {
                            "source_name": clean_source,
                            "target_name": clean_target,
                            "rel_type": rel_type,
                            "context": clean_context,
                            "confidence": confidence,
                            "source_doc": source_doc,
                            "page": page
                        })
                    return  # Success with generic type
                except Exception as e2:
                    if attempt < max_retries - 1:
                        import time
                        time.sleep(1)  # Wait 1 second before retry
                        continue
                    else:
                        print(f"    [WARN] Failed to create relationship {clean_source} -> {clean_target} after {max_retries} attempts: {e2}")
                        return
            elif attempt < max_retries - 1:
                import time
                time.sleep(1)  # Wait 1 second before retry
                continue
            else:
                print(f"    [WARN] Failed to create relationship {clean_source} -> {clean_target} after {max_retries} attempts: {e}")
                return


def process_chunk(chunk: Document, model: ChatOpenAI, driver):
    """Process a single document chunk: extract entities and relationships."""
    text = chunk.page_content
    source = chunk.metadata.get("source", "unknown")
    page = chunk.metadata.get("page", 0)
    
    if not text.strip():
        return
    
    filename = os.path.basename(source)
    print(f"Processing: {filename} - Page {page + 1}")
    print(f"  Text length: {len(text)} characters")
    
    # Extract entities
    print(f"  [1/2] Starting entity extraction...")
    entity_start = time.time()
    try:
        entities = extract_entities_hybrid(text, model)
        entity_time = time.time() - entity_start
        print(f"  [OK] Entities: {len(entities)} found ({entity_time:.1f}s)")
    except Exception as e:
        entity_time = time.time() - entity_start
        print(f"  [ERROR] Entity extraction failed after {entity_time:.1f}s: {e}")
        return
    
    # Create entity nodes
    for entity in entities:
        try:
            create_entity_node(driver, entity, source, page)
        except Exception as e:
            # If driver connection is lost, try to refresh it
            if "routing information" in str(e).lower() or "connection" in str(e).lower():
                from get_graph_db import get_graph_db
                driver = get_graph_db()  # Try to refresh connection
                if driver:
                    create_entity_node(driver, entity, source, page)  # Retry once
                else:
                    print(f"    [WARN] Could not refresh Neo4j connection, skipping entity: {entity.get('name', 'unknown')}")
            else:
                print(f"    [WARN] Failed to create entity node: {e}")
    
    # Extract relationships
    if len(entities) >= 2:
        print(f"  [2/2] Starting relationship extraction with {len(entities)} entities...")
        rel_start = time.time()
        try:
            relationships = extract_relationships(text, entities, model)
            rel_time = time.time() - rel_start
            if len(relationships) > 0:
                print(f"  [OK] Relationships: {len(relationships)} found ({rel_time:.1f}s)")
            else:
                print(f"  [OK] Relationships: {len(relationships)} found ({rel_time:.1f}s) - No relationships detected")
        except Exception as e:
            rel_time = time.time() - rel_start
            print(f"  [ERROR] Relationship extraction failed after {rel_time:.1f}s: {e}")
            relationships = []
        
        # Create relationships
        for rel in relationships:
            try:
                create_relationship(
                    driver,
                    rel["source"],
                    rel["target"],
                    rel["relationship_type"],
                    rel.get("context", ""),
                    rel.get("confidence", "MEDIUM"),
                    source,
                    page
                )
            except Exception as e:
                # If driver connection is lost, try to refresh it
                if "routing information" in str(e).lower() or "connection" in str(e).lower():
                    from get_graph_db import get_graph_db
                    driver = get_graph_db()  # Try to refresh connection
                    if driver:
                        create_relationship(
                            driver,
                            rel["source"],
                            rel["target"],
                            rel["relationship_type"],
                            rel.get("context", ""),
                            rel.get("confidence", "MEDIUM"),
                            source,
                            page
                        )  # Retry once
                    else:
                        print(f"    [WARN] Could not refresh Neo4j connection, skipping relationship")
                else:
                    print(f"    [WARN] Failed to create relationship: {e}")
    else:
        print(f"  [SKIP] Skipping relationships (need at least 2 entities)")


def is_chunk_processed(driver, source: str, page: int) -> bool:
    """Check if a chunk (document page) has already been processed."""
    try:
        with driver.session() as session:
            result = session.run("""
                MATCH (e:Entity)
                WHERE e.last_seen_in = $source AND e.last_seen_page = $page
                RETURN count(e) as count
                LIMIT 1
            """, {"source": source, "page": page})
            count = result.single()["count"]
            return count > 0
    except Exception:
        return False


def build_graph(documents: List[Document], model: ChatOpenAI, driver, batch_size: int = 5, skip_processed: bool = True):
    """Build the knowledge graph from documents."""
    chunks = split_documents(documents)
    total_chunks = len(chunks)
    
    # Check how many chunks are already processed
    if skip_processed:
        processed_count = 0
        print(f"Checking for already processed chunks...")
        for chunk in chunks:
            source = chunk.metadata.get("source", "unknown")
            page = chunk.metadata.get("page", 0)
            if is_chunk_processed(driver, source, page):
                processed_count += 1
        
        if processed_count > 0:
            print(f"Found {processed_count} already processed chunks (will be skipped)")
            remaining = total_chunks - processed_count
            print(f"Remaining chunks to process: {remaining}")
        else:
            print(f"No previously processed chunks found. Processing all {total_chunks} chunks.")
    
    print(f"\n{'='*60}")
    print(f"Building knowledge graph from {total_chunks} chunks")
    if skip_processed and processed_count > 0:
        print(f"  ({processed_count} already processed, {total_chunks - processed_count} to process)")
    print(f"{'='*60}")
    print(f"Note: Each chunk requires LLM processing (entity + relationship extraction)")
    print(f"Estimated time: ~5-10 seconds per chunk")
    remaining_chunks = total_chunks - processed_count if skip_processed else total_chunks
    print(f"Total estimated time: ~{remaining_chunks * 7 // 60} - {remaining_chunks * 10 // 60} minutes")
    print(f"{'='*60}\n")
    
    start_time = time.time()
    chunk_times = []
    skipped_count = 0
    
    for i, chunk in enumerate(chunks, 1):
        source = chunk.metadata.get("source", "unknown")
        page = chunk.metadata.get("page", 0)
        
        # Skip if already processed
        if skip_processed and is_chunk_processed(driver, source, page):
            skipped_count += 1
            if i % batch_size == 0:
                filename = os.path.basename(source)
                print(f"[{i}/{total_chunks}] SKIPPED: {filename} - Page {page + 1} (already processed)")
            continue
        chunk_start = time.time()
        try:
            process_chunk(chunk, model, driver)
            
            chunk_elapsed = time.time() - chunk_start
            chunk_times.append(chunk_elapsed)
            
            # Calculate statistics
            total_elapsed = time.time() - start_time
            if len(chunk_times) > 0:
                avg_time_per_chunk = sum(chunk_times) / len(chunk_times)
            else:
                avg_time_per_chunk = 7  # Default estimate
            remaining_chunks = total_chunks - i - skipped_count
            estimated_remaining = avg_time_per_chunk * remaining_chunks
            
            # Progress update every chunk (with detailed info every batch_size)
            processed_so_far = i - skipped_count
            if processed_so_far % batch_size == 0 or processed_so_far == 1:
                progress_pct = (processed_so_far / (total_chunks - skipped_count)) * 100 if (total_chunks - skipped_count) > 0 else 0
                print(f"\n{'='*60}")
                print(f"Progress: {processed_so_far}/{total_chunks - skipped_count} chunks processed ({progress_pct:.1f}%)")
                if skipped_count > 0:
                    print(f"Skipped: {skipped_count} already processed chunks")
                print(f"Elapsed: {total_elapsed/60:.1f} minutes")
                print(f"Avg time/chunk: {avg_time_per_chunk:.1f}s")
                print(f"Estimated remaining: {estimated_remaining/60:.1f} minutes")
                print(f"{'='*60}\n")
            else:
                # Brief update for other chunks
                progress_pct = (processed_so_far / (total_chunks - skipped_count)) * 100 if (total_chunks - skipped_count) > 0 else 0
                print(f"[{processed_so_far}/{total_chunks - skipped_count}] {progress_pct:.1f}% - ETA: {estimated_remaining/60:.1f} min")
                
        except Exception as e:
            error_msg = str(e)
            if "routing information" in error_msg.lower() or "connection" in error_msg.lower():
                print(f"\n[ERROR] Neo4j connection error on chunk {i}: {e}")
                print(f"  [INFO] This is usually temporary. The script will continue with the next chunk.")
                print(f"  [INFO] If this persists, check that Neo4j is running and accessible.")
            else:
                print(f"\n[ERROR] Error processing chunk {i}: {e}")
            continue
    
    elapsed = time.time() - start_time
    processed_count = len(chunk_times)
    print(f"\n{'='*60}")
    print(f"COMPLETED: Processed {processed_count} chunks in {elapsed/60:.1f} minutes")
    if skipped_count > 0:
        print(f"Skipped {skipped_count} already processed chunks")
    if processed_count > 0:
        print(f"Average time per chunk: {sum(chunk_times)/len(chunk_times):.1f}s")
    print(f"{'='*60}\n")


def get_graph_stats(driver):
    """Get statistics about the graph."""
    with driver.session() as session:
        node_count = session.run("MATCH (n) RETURN count(n) as count").single()["count"]
        rel_count = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()["count"]
        entity_types = session.run("""
            MATCH (n:Entity)
            RETURN DISTINCT n.type as type, count(*) as count
            ORDER BY count DESC
            LIMIT 10
        """).data()
        
        print(f"\nGraph Statistics:")
        print(f"  Total nodes: {node_count}")
        print(f"  Total relationships: {rel_count}")
        print(f"  Top entity types:")
        for item in entity_types:
            print(f"    - {item['type']}: {item['count']}")


def main():
    parser = argparse.ArgumentParser(description="Build Neo4j knowledge graph from PDFs")
    parser.add_argument("--reset", action="store_true", help="Clear existing graph before building")
    parser.add_argument("--chunk-size", type=int, default=4000, help="Chunk size for processing")
    parser.add_argument("--chunk-overlap", type=int, default=200, help="Chunk overlap")
    parser.add_argument("--no-skip", action="store_true", help="Process all chunks even if already processed")
    args = parser.parse_args()
    
    # Initialize
    driver = get_graph_db()
    if driver is None:
        print("\n[ERROR] Could not connect to Neo4j.")
        print("Please start Neo4j before running this script.")
        print("See NEO4J_SETUP.md for installation instructions.\n")
        return
    
    # Get API key from .env file
    api_key = os.getenv("CEREBRAS_API_KEY")
    if not api_key or api_key == "your-cerebras-api-key-here":
        print("[ERROR] No API key found. Please add CEREBRAS_API_KEY to your .env file.")
        return
    
    # Initialize model with Cerebras API
    model = ChatOpenAI(
        model=BASE_MODEL_NAME,
        temperature=0.0,
        api_key=api_key,
        base_url=CEREBRAS_API_BASE,
        max_tokens=4096  # Set reasonable max tokens for responses
    )
    print(f"[INFO] Using Cerebras API with model: {BASE_MODEL_NAME}\n")
    
    # Clear graph if requested
    if args.reset:
        print("Clearing existing graph...")
        try:
            clear_graph()
            print("Graph cleared.\n")
        except ConnectionError as e:
            print(f"[ERROR] {e}\n")
            return
    
    # Load documents
    print("Loading PDF documents from data/ folder...")
    load_start = time.time()
    documents = load_documents()
    load_time = time.time() - load_start
    print(f"[OK] Loaded {len(documents)} document pages in {load_time:.1f}s\n")
    
    # Build graph
    build_graph(documents, model, driver, skip_processed=not args.no_skip)
    
    # Show statistics
    get_graph_stats(driver)


if __name__ == "__main__":
    main()

