"""
Neo4j database connection helper for Graph RAG.
"""
import os
from neo4j import GraphDatabase
from typing import Optional


# Neo4j connection settings (can be overridden via environment variables)
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "123456789")

# Singleton driver instance
_driver: Optional[GraphDatabase.driver] = None


def get_graph_db():
    """
    Get or create Neo4j database driver (singleton pattern).
    Returns None if connection cannot be established.
    """
    global _driver
    if _driver is None:
        try:
            _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
            # Test connection
            _driver.verify_connectivity()
            print(f"[OK] Connected to Neo4j at {NEO4J_URI}")
            return _driver
        except Exception as e:
            print(f"[ERROR] Could not connect to Neo4j: {e}")
            print("\nPlease ensure Neo4j is running:")
            print("  1. Install Neo4j Desktop: https://neo4j.com/download/")
            print("  2. Or use Docker: docker run -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:latest")
            print("  3. Start Neo4j and ensure it's running on port 7687")
            print(f"\nConnection details:")
            print(f"  URI: {NEO4J_URI}")
            print(f"  User: {NEO4J_USER}")
            print(f"  Password: {'*' * len(NEO4J_PASSWORD)}")
            if _driver:
                try:
                    _driver.close()
                except:
                    pass
            _driver = None
            return None
    
    # Verify connection is still alive
    try:
        _driver.verify_connectivity()
    except Exception:
        # Connection lost, recreate it
        try:
            _driver.close()
        except:
            pass
        _driver = None
        return get_graph_db()  # Recursively try to reconnect
    
    return _driver


def close_graph_db():
    """Close the Neo4j driver connection."""
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def clear_graph():
    """Clear all nodes and relationships from the graph."""
    driver = get_graph_db()
    if driver is None:
        raise ConnectionError("Cannot clear graph: Neo4j is not connected. Please start Neo4j first.")
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
        print("Graph cleared successfully")


if __name__ == "__main__":
    # Test connection
    db = get_graph_db()
    if db:
        with db.session() as session:
            result = session.run("RETURN 1 as test")
            print("Neo4j connection test:", result.single()["test"])

