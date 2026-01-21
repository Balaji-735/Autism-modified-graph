import argparse
import os
import shutil
import time
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from get_embedding_function import get_embedding_function
from langchain_chroma import Chroma
from chromadb.config import Settings

# Try to import tqdm for progress bars, fallback to simple progress if not available
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False


CHROMA_PATH = "chroma"
DATA_PATH = "data"


def main():

    # Check if the database should be cleared (using the --clear flag).
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Reset the database.")
    args = parser.parse_args()
    if args.reset:
        print("Clearing Database")
        clear_database()

    # Create (or update) the data store.
    documents = load_documents()
    chunks = split_documents(documents)
    add_to_chroma(chunks)


def load_documents():
    print("Loading PDF documents from data/ folder...")
    start_time = time.time()
    document_loader = PyPDFDirectoryLoader(DATA_PATH)
    documents = document_loader.load()
    load_time = time.time() - start_time
    print(f"✓ Loaded {len(documents)} document pages in {load_time:.2f}s\n")
    return documents


def split_documents(documents: list[Document]):
    print("Splitting documents into chunks...")
    start_time = time.time()
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=80,
        length_function=len,
        is_separator_regex=False,
    )
    chunks = text_splitter.split_documents(documents)
    split_time = time.time() - start_time
    print(f"✓ Created {len(chunks)} chunks in {split_time:.2f}s\n")
    return chunks


def add_to_chroma(chunks: list[Document]):
    # Configure Chroma for better handling of large datasets
    client_settings = Settings(
        anonymized_telemetry=False,
        is_persistent=True,
        persist_directory=CHROMA_PATH,
    )
    
    # Load the existing database with optimized settings
    db = Chroma(
        persist_directory=CHROMA_PATH,
        embedding_function=get_embedding_function(),
        client_settings=client_settings
    )

    # Calculate Page IDs.
    chunks_with_ids = calculate_chunk_ids(chunks)

    # Add or Update the documents.
    existing_items = db.get(include=[])  # IDs are always included by default
    existing_ids = set(existing_items["ids"])
    print(f"Number of existing documents in DB: {len(existing_ids)}")

    # Only add documents that don't exist in the DB.
    new_chunks = []
    for chunk in chunks_with_ids:
        if chunk.metadata["id"] not in existing_ids:
            new_chunks.append(chunk)

    if len(new_chunks):
        print(f"Adding {len(new_chunks)} new documents to vector database...")
        print("This may take a while as embeddings are being generated...\n")
        
        batch_size = 1000
        total_batches = (len(new_chunks) + batch_size - 1) // batch_size
        start_time = time.time()
        
        # Create progress indicator
        if HAS_TQDM:
            pbar = tqdm(total=len(new_chunks), desc="Processing chunks", unit="chunk")
        else:
            print(f"Progress: 0/{len(new_chunks)} chunks (0%)")
        
        for i in range(0, len(new_chunks), batch_size):
            batch_chunks = new_chunks[i:i+batch_size]
            batch_ids = [chunk.metadata["id"] for chunk in batch_chunks]
            
            # Add batch to database
            batch_start = time.time()
            db.add_documents(batch_chunks, ids=batch_ids)
            batch_time = time.time() - batch_start
            
            # Update progress
            processed = min(i + batch_size, len(new_chunks))
            if HAS_TQDM:
                pbar.update(len(batch_chunks))
            else:
                percentage = (processed / len(new_chunks)) * 100
                elapsed = time.time() - start_time
                rate = processed / elapsed if elapsed > 0 else 0
                remaining = (len(new_chunks) - processed) / rate if rate > 0 else 0
                print(f"Progress: {processed}/{len(new_chunks)} chunks ({percentage:.1f}%) | "
                      f"Batch {i//batch_size + 1}/{total_batches} | "
                      f"Rate: {rate:.1f} chunks/s | "
                      f"ETA: {remaining:.0f}s", end='\r')
        
        if HAS_TQDM:
            pbar.close()
        else:
            print()  # New line after progress
        
        total_time = time.time() - start_time
        print(f"\n✓ Successfully added {len(new_chunks)} documents in {total_time:.2f}s")
        print(f"  Average rate: {len(new_chunks)/total_time:.1f} chunks/second\n")
    else:
        print("No new documents to add")


def calculate_chunk_ids(chunks):

    # This will create IDs like "data/monopoly.pdf:6:2"
    # Page Source : Page Number : Chunk Index

    last_page_id = None
    current_chunk_index = 0

    for chunk in chunks:
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        current_page_id = f"{source}:{page}"

        # If the page ID is the same as the last one, increment the index.
        if current_page_id == last_page_id:
            current_chunk_index += 1
        else:
            current_chunk_index = 0

        # Calculate the chunk ID.
        chunk_id = f"{current_page_id}:{current_chunk_index}"
        last_page_id = current_page_id

        # Add it to the page meta-data.
        chunk.metadata["id"] = chunk_id

    return chunks


def clear_database():
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)


if __name__ == "__main__":
    main()
