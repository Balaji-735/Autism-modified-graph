# Neo4j Setup Guide for Graph RAG

This guide will help you install and configure Neo4j for the Graph RAG system.

## Quick Start Options

### Option 1: Neo4j Desktop (Recommended for Windows)

1. **Download Neo4j Desktop**
   - Visit: https://neo4j.com/download/
   - Download Neo4j Desktop for Windows
   - Install the application

2. **Create a New Database**
   - Open Neo4j Desktop
   - Click "New Project"
   - Click "Add Database" → "Create a Local Database"
   - Set password: `password` (or update in `get_graph_db.py`)
   - Click "Start" to start the database

3. **Verify Connection**
   - The database should show "Active" status
   - Default connection: `bolt://localhost:7687`

### Option 2: Docker (Quick Setup)

1. **Install Docker Desktop** (if not already installed)
   - Download from: https://www.docker.com/products/docker-desktop

2. **Run Neo4j Container**
   ```bash
   docker run -d \
     --name neo4j-graphrag \
     -p 7474:7474 \
     -p 7687:7687 \
     -e NEO4J_AUTH=neo4j/password \
     neo4j:latest
   ```

3. **Verify it's Running**
   ```bash
   docker ps
   ```
   You should see the neo4j container running.

4. **Access Neo4j Browser** (Optional)
   - Open: http://localhost:7474
   - Login with: `neo4j` / `password`

### Option 3: Neo4j Community Edition (Manual Install)

1. **Download Neo4j Community Edition**
   - Visit: https://neo4j.com/download-center/#community
   - Download for Windows

2. **Install and Start**
   - Extract and run `neo4j.bat` (or `neo4j console`)
   - Default port: 7687

## Configuration

### Default Connection Settings

The system uses these default settings (in `get_graph_db.py`):

```python
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"
```

### Custom Configuration

You can override these using environment variables:

```bash
# Windows PowerShell
$env:NEO4J_URI="bolt://localhost:7687"
$env:NEO4J_USER="neo4j"
$env:NEO4J_PASSWORD="your_password"

# Windows CMD
set NEO4J_URI=bolt://localhost:7687
set NEO4J_USER=neo4j
set NEO4J_PASSWORD=your_password

# Linux/Mac
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="your_password"
```

## Verify Installation

Test the connection:

```bash
python get_graph_db.py
```

You should see:
```
✓ Connected to Neo4j at bolt://localhost:7687
Neo4j connection test: 1
```

## Troubleshooting

### Error: "Connection refused"

**Problem**: Neo4j is not running

**Solution**:
1. Check if Neo4j is running:
   - Neo4j Desktop: Check if database shows "Active"
   - Docker: Run `docker ps` to see if container is running
   - Manual: Check if Neo4j process is running

2. Start Neo4j:
   - Neo4j Desktop: Click "Start" on your database
   - Docker: `docker start neo4j-graphrag`
   - Manual: Run `neo4j start` or `neo4j console`

### Error: "Authentication failed"

**Problem**: Wrong username/password

**Solution**:
1. Check your Neo4j password
2. Update `get_graph_db.py` or set environment variables
3. For Docker, ensure `NEO4J_AUTH` matches your credentials

### Error: "Port 7687 already in use"

**Problem**: Another Neo4j instance is running

**Solution**:
1. Stop the existing Neo4j instance
2. Or change the port in Neo4j configuration
3. Update `NEO4J_URI` to use the new port

## Next Steps

Once Neo4j is running, you can:

1. **Build the knowledge graph**:
   ```bash
   python populate_graph.py --reset
   ```

2. **Start the API server**:
   ```bash
   python api_server.py
   ```

3. **Query the graph** via the frontend or API

## Resources

- Neo4j Documentation: https://neo4j.com/docs/
- Neo4j Python Driver: https://neo4j.com/docs/python-manual/current/
- Neo4j Browser: http://localhost:7474 (when running)




