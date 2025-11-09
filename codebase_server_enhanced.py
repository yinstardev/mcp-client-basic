#!/usr/bin/env python3
"""
Enhanced Codebase MCP Server with Vector Embeddings
Supports semantic search using local embeddings (no API needed!)
"""

import os
import json
from pathlib import Path
from typing import List, Optional
import logging
import sys
import hashlib
from dotenv import load_dotenv

from mcp.server.fastmcp import FastMCP

# Load environment variables
load_dotenv()

# Vector search imports
try:
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    print("⚠️  Embeddings not available. Install with: pip install chromadb sentence-transformers torch")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("codebase-enhanced-mcp")

# ==================== CONFIGURATION ====================
# Load from environment variables
CODEBASE_PATH = os.getenv("CODEBASE_PATH", "./")
CODEBASE_NAME = os.path.basename(CODEBASE_PATH.rstrip("/"))

# Vector DB settings
VECTOR_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")  # Fast, works offline, 384 dimensions
CHUNK_SIZE = 1000  # characters per chunk
CHUNK_OVERLAP = 200  # overlap between chunks

# File filtering
IGNORED_DIRS = {
    "node_modules", ".git", "dist", "build", "__pycache__", 
    ".next", ".venv", "venv", "coverage", ".pytest_cache",
    ".vercel", ".turbo", "out"
}
IGNORED_FILES = {".DS_Store", ".env", ".env.local", "package-lock.json", "yarn.lock"}
MAX_FILE_SIZE = 500000  # 500KB

# Initialize FastMCP server
mcp = FastMCP("codebase-enhanced")

# Global state
embedding_model = None
chroma_client = None
collection = None

def init_embeddings():
    """Initialize embedding model and vector database."""
    global embedding_model, chroma_client, collection
    
    if not EMBEDDINGS_AVAILABLE:
        logger.warning("Embeddings not available - vector search disabled")
        return False
    
    try:
        logger.info(f"Loading embedding model: {EMBEDDING_MODEL}")
        embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        
        logger.info(f"Initializing ChromaDB at: {VECTOR_DB_PATH}")
        chroma_client = chromadb.PersistentClient(
            path=VECTOR_DB_PATH,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        collection_name = f"codebase_{CODEBASE_NAME}".replace("-", "_")
        try:
            collection = chroma_client.get_collection(name=collection_name)
            logger.info(f"✅ Loaded existing collection: {collection.count()} chunks")
        except Exception:
            collection = chroma_client.create_collection(
                name=collection_name,
                metadata={"description": f"Code embeddings for {CODEBASE_NAME}"}
            )
            logger.info(f"✅ Created new collection: {collection_name}")
        
        return True
    except Exception as e:
        logger.error(f"Failed to initialize embeddings: {e}")
        return False

def is_text_file(file_path: Path) -> bool:
    """Check if a file is likely a text file."""
    text_extensions = {
        '.py', '.js', '.ts', '.tsx', '.jsx', '.json', '.md', '.txt',
        '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf',
        '.html', '.css', '.scss', '.sass', '.less',
        '.java', '.c', '.cpp', '.h', '.hpp', '.go', '.rs',
        '.sh', '.bash', '.zsh', '.fish',
        '.sql', '.graphql', '.proto',
        '.vue', '.svelte', '.astro', '.xml'
    }
    return file_path.suffix.lower() in text_extensions

def chunk_text(text: str, file_path: str) -> List[dict]:
    """Split text into overlapping chunks."""
    chunks = []
    lines = text.split('\n')
    
    current_chunk = []
    current_size = 0
    start_line = 1
    
    for i, line in enumerate(lines, 1):
        line_size = len(line) + 1  # +1 for newline
        
        if current_size + line_size > CHUNK_SIZE and current_chunk:
            # Save current chunk
            chunk_text = '\n'.join(current_chunk)
            chunks.append({
                "text": chunk_text,
                "file": file_path,
                "start_line": start_line,
                "end_line": i - 1
            })
            
            # Start new chunk with overlap
            overlap_lines = []
            overlap_size = 0
            for line in reversed(current_chunk):
                if overlap_size + len(line) > CHUNK_OVERLAP:
                    break
                overlap_lines.insert(0, line)
                overlap_size += len(line)
            
            current_chunk = overlap_lines
            current_size = overlap_size
            start_line = i - len(overlap_lines)
        
        current_chunk.append(line)
        current_size += line_size
    
    # Add final chunk
    if current_chunk:
        chunks.append({
            "text": '\n'.join(current_chunk),
            "file": file_path,
            "start_line": start_line,
            "end_line": len(lines)
        })
    
    return chunks

def get_file_hash(file_path: Path) -> str:
    """Get hash of file for change detection."""
    try:
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return ""

def search_text_in_files(base_path: Path, query: str, max_results: int = 20) -> List[dict]:
    """Fallback text search when embeddings unavailable."""
    results = []
    query_lower = query.lower()
    
    for root, dirs, files in os.walk(base_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        
        root_path = Path(root)
        for file in files:
            if file in IGNORED_FILES:
                continue
            
            file_path = root_path / file
            
            if not is_text_file(file_path):
                continue
            
            if file_path.stat().st_size > MAX_FILE_SIZE:
                continue
            
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    matches = []
                    
                    for i, line in enumerate(lines, 1):
                        if query_lower in line.lower():
                            matches.append({
                                "line_number": i,
                                "line": line.strip()
                            })
                            
                            if len(matches) >= 3:
                                break
                    
                    if matches:
                        rel_path = file_path.relative_to(base_path)
                        results.append({
                            "file": str(rel_path),
                            "matches": matches,
                            "score": len(matches) / 3.0  # Simple scoring
                        })
                        
                        if len(results) >= max_results:
                            break
            except Exception:
                continue
        
        if len(results) >= max_results:
            break
    
    return results

# ==================== MCP TOOLS ====================

@mcp.tool()
async def index_codebase(force_reindex: bool = False) -> str:
    """
    Index the codebase for semantic search.
    This creates vector embeddings of all code files.
    
    Args:
        force_reindex: If True, reindex all files even if already indexed
        
    Returns:
        Status message with indexing statistics
    """
    if not EMBEDDINGS_AVAILABLE:
        return "❌ Embeddings not available. Install: pip install chromadb sentence-transformers torch"
    
    if not init_embeddings():
        return "❌ Failed to initialize embeddings"
    
    base_path = Path(CODEBASE_PATH)
    if not base_path.exists():
        return f"❌ Codebase path not found: {CODEBASE_PATH}"
    
    logger.info(f"Starting codebase indexing: {CODEBASE_PATH}")
    
    files_processed = 0
    chunks_created = 0
    files_skipped = 0
    
    for root, dirs, files in os.walk(base_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        
        for file in files:
            if file in IGNORED_FILES:
                continue
            
            file_path = Path(root) / file
            
            if not is_text_file(file_path):
                continue
            
            if file_path.stat().st_size > MAX_FILE_SIZE:
                files_skipped += 1
                continue
            
            try:
                rel_path = str(file_path.relative_to(base_path))
                file_hash = get_file_hash(file_path)
                doc_id = f"{rel_path}_{file_hash}"
                
                # Check if already indexed
                if not force_reindex:
                    try:
                        existing = collection.get(ids=[doc_id])
                        if existing['ids']:
                            files_skipped += 1
                            continue
                    except Exception:
                        pass
                
                # Read and chunk file
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                chunks = chunk_text(content, rel_path)
                
                # Generate embeddings and store
                for i, chunk in enumerate(chunks):
                    chunk_id = f"{doc_id}_chunk_{i}"
                    embedding = embedding_model.encode(chunk["text"]).tolist()
                    
                    collection.add(
                        ids=[chunk_id],
                        embeddings=[embedding],
                        documents=[chunk["text"]],
                        metadatas=[{
                            "file": chunk["file"],
                            "start_line": chunk["start_line"],
                            "end_line": chunk["end_line"],
                            "chunk_index": i
                        }]
                    )
                    chunks_created += 1
                
                files_processed += 1
                
                if files_processed % 10 == 0:
                    logger.info(f"Indexed {files_processed} files, {chunks_created} chunks")
                    
            except Exception as e:
                logger.error(f"Error indexing {file}: {e}")
                continue
    
    result = f"""✅ Indexing complete!

Files processed: {files_processed}
Files skipped: {files_skipped}
Total chunks: {chunks_created}
Collection size: {collection.count()}

You can now use semantic_search_code for intelligent code search!"""
    
    logger.info(result)
    return result

@mcp.tool()
async def semantic_search_code(query: str, max_results: int = 10) -> str:
    """
    Search code using semantic similarity (understands meaning, not just keywords).
    
    Args:
        query: What you're looking for (e.g., "authentication logic", "API endpoints")
        max_results: Maximum number of results (default: 10)
        
    Returns:
        Relevant code snippets with file paths and line numbers
    """
    if not EMBEDDINGS_AVAILABLE or collection is None:
        # Fallback to text search
        logger.info("Using fallback text search")
        base_path = Path(CODEBASE_PATH)
        results = search_text_in_files(base_path, query, max_results)
        
        if not results:
            return f"No results found for '{query}'"
        
        output = [f"Found {len(results)} results (text search):\n"]
        for result in results:
            output.append(f"\n📄 {result['file']}")
            for match in result['matches']:
                output.append(f"  Line {match['line_number']}: {match['line']}")
        
        return "\n".join(output)
    
    logger.info(f"Semantic search for: {query}")
    
    if collection.count() == 0:
        return "❌ Codebase not indexed yet. Run index_codebase first!"
    
    # Generate query embedding
    query_embedding = embedding_model.encode(query).tolist()
    
    # Search
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(max_results, collection.count())
    )
    
    if not results['documents'][0]:
        return f"No results found for '{query}'"
    
    # Format results
    output = [f"Found {len(results['documents'][0])} relevant code sections:\n"]
    
    for i, (doc, metadata, distance) in enumerate(zip(
        results['documents'][0],
        results['metadatas'][0],
        results['distances'][0]
    ), 1):
        similarity = 1 - distance  # Convert distance to similarity
        output.append(f"\n{i}. 📄 {metadata['file']} (lines {metadata['start_line']}-{metadata['end_line']}) [similarity: {similarity:.2f}]")
        
        # Show preview (first 300 chars)
        preview = doc[:300] + "..." if len(doc) > 300 else doc
        output.append(f"```\n{preview}\n```")
    
    return "\n".join(output)

@mcp.tool()
async def read_file(file_path: str) -> str:
    """
    Read the full contents of a file from the codebase.
    
    Args:
        file_path: Relative path to the file
        
    Returns:
        File contents
    """
    base_path = Path(CODEBASE_PATH)
    full_path = base_path / file_path
    
    try:
        full_path = full_path.resolve()
        full_path.relative_to(base_path.resolve())
    except (ValueError, RuntimeError):
        return f"❌ Access denied: {file_path}"
    
    if not full_path.exists():
        return f"❌ File not found: {file_path}"
    
    if full_path.stat().st_size > MAX_FILE_SIZE:
        return f"❌ File too large: {file_path}"
    
    try:
        with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return f"File: {file_path}\n\n{content}"
    except Exception as e:
        return f"❌ Error reading file: {e}"

@mcp.tool()
async def list_files(pattern: str = "*", max_results: int = 50) -> str:
    """
    List files in the codebase matching a pattern.
    
    Args:
        pattern: Search pattern (default: "*" for all)
        max_results: Maximum results (default: 50)
        
    Returns:
        List of matching files
    """
    base_path = Path(CODEBASE_PATH)
    
    if not base_path.exists():
        return f"❌ Codebase not found: {CODEBASE_PATH}"
    
    results = []
    
    for root, dirs, files in os.walk(base_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        
        for file in files:
            if file in IGNORED_FILES:
                continue
            
            if pattern == "*" or pattern.lower() in file.lower():
                file_path = Path(root) / file
                if is_text_file(file_path):
                    rel_path = file_path.relative_to(base_path)
                    results.append(str(rel_path))
                    
                    if len(results) >= max_results:
                        break
        
        if len(results) >= max_results:
            break
    
    if not results:
        return f"No files found matching '{pattern}'"
    
    return f"Found {len(results)} files:\n" + "\n".join(f"  📄 {f}" for f in results)

@mcp.tool()
async def get_codebase_stats() -> str:
    """Get statistics about the indexed codebase."""
    base_path = Path(CODEBASE_PATH)
    
    if not base_path.exists():
        return f"❌ Codebase not found: {CODEBASE_PATH}"
    
    stats = {
        "total_files": 0,
        "total_size": 0,
        "file_types": {},
        "indexed_chunks": collection.count() if collection else 0,
        "embeddings_enabled": EMBEDDINGS_AVAILABLE
    }
    
    for root, dirs, files in os.walk(base_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        
        for file in files:
            if file in IGNORED_FILES:
                continue
            
            file_path = Path(root) / file
            if is_text_file(file_path):
                stats["total_files"] += 1
                stats["total_size"] += file_path.stat().st_size
                
                ext = file_path.suffix or "no extension"
                stats["file_types"][ext] = stats["file_types"].get(ext, 0) + 1
    
    output = f"""Codebase: {CODEBASE_NAME}
Path: {CODEBASE_PATH}
Total files: {stats['total_files']}
Total size: {stats['total_size'] / 1024 / 1024:.2f} MB
Indexed chunks: {stats['indexed_chunks']}
Embeddings: {'✅ Enabled' if stats['embeddings_enabled'] else '❌ Disabled'}

Top file types:
"""
    
    for ext, count in sorted(stats["file_types"].items(), key=lambda x: -x[1])[:10]:
        output += f"  {ext}: {count} files\n"
    
    return output

def main():
    """Main entry point."""
    logger.info(f"Starting Enhanced Codebase MCP Server")
    logger.info(f"Codebase: {CODEBASE_PATH}")
    
    if not Path(CODEBASE_PATH).exists():
        logger.error(f"❌ Codebase path not found: {CODEBASE_PATH}")
        logger.error("Update CODEBASE_PATH in the script!")
        sys.exit(1)
    
    # Try to initialize embeddings
    if EMBEDDINGS_AVAILABLE:
        init_embeddings()
        logger.info("✅ Vector search enabled")
    else:
        logger.warning("⚠️  Vector search disabled (dependencies not installed)")
        logger.warning("Install with: pip install chromadb sentence-transformers torch")
    
    logger.info("Available tools: index_codebase, semantic_search_code, read_file, list_files, get_codebase_stats")
    
    try:
        mcp.run(transport='stdio')
    except KeyboardInterrupt:
        logger.info("Shutting down")
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

