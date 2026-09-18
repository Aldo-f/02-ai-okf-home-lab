#!/usr/bin/env python3
"""
Health check script for OKF RAG API.
Tests both /search (classifier + LLM) and /search/raw (raw snippet) 
with the same questions, cycling through a fixed list in order.
"""

import sys
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta
from pathlib import Path

# Load API key from env file
def load_api_key():
    env_path = Path("/home/aldo/dev/02-ai-okf-home-lab/.env")
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith("RAG_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"\'')
    return None

# Test questions: mix of domain-specific and off-topic (fixed order)
TEST_QUESTIONS = [
    # Domain questions (should find docs)
    "How to restart Jellyfin?",
    "What is the default port for Traefik?",
    "How to add a new Docker service?",
    "How to backup Nextcloud?",
    "Where are the Docker Compose files stored?",
    "How to update the home-lab software?",
    "What is the home-lab IP range?",
    "How to enable hardware transcoding in Jellyfin?",
    # Off-topic questions (probably not in docs)
    "What is the weather today?",
    "How do I bake a chocolate cake?",
    "Who is the president of the United States?",
    "What is the capital of France?",
    "How does photosynthesis work?",
    "What is the best programming language?",
    "Is there a cure for cancer?",
    "How many stars are in the Milky Way?",
]

QUESTIONS_PER_RUN = 2
STATE_FILE = Path("/home/aldo/logs/okf-rag-health-state.json")

def load_state():
    """Load current index from state file"""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text()).get("index", 0)
        except:
            pass
    return 0

def save_state(index):
    """Save current index to state file"""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps({"index": index, "total_questions": len(TEST_QUESTIONS)}))

def get_questions_for_run():
    """Get QUESTIONS_PER_RUN questions in order, cycling through the list"""
    index = load_state()
    questions = []
    for i in range(QUESTIONS_PER_RUN):
        idx = (index + i) % len(TEST_QUESTIONS)
        questions.append(TEST_QUESTIONS[idx])
    # Save next index
    save_state((index + QUESTIONS_PER_RUN) % len(TEST_QUESTIONS))
    return questions

def call_endpoint(question, api_key, endpoint="search"):
    """Call /search or /search/raw endpoint"""
    url = f"http://127.0.0.1:8000/{endpoint}"
    payload = json.dumps({"question": question, "k": 2}).encode()
    
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": api_key
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except urllib.error.URLError as e:
        return {"error": str(e), "question": question, "endpoint": endpoint}
    except Exception as e:
        return {"error": str(e), "question": question, "endpoint": endpoint}

def log_result(result, question, endpoint, output_file):
    """Log result to file with automatic rotation"""
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "question": question,
        "endpoint": endpoint,
        "result": result
    }
    
    # Rotate log file when it exceeds 5 MB (keeps the last 7 days)
    rotate_log(output_file)
    
    with open(output_file, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    
    # Print to stdout
    status = "OK" if "error" not in result else "ERROR"
    relevance = result.get("confidence", 0)
    sources = len(result.get("sources", []))
    classified = result.get("classified_as", "N/A")
    
    print(f"[{timestamp}] {endpoint:10s} | {status:4s} | Relevance: {relevance:.2f} | Sources: {sources} | Class: {classified:12s} | Q: {question[:45]}")

def rotate_log(output_file, max_size_mb=5, keep_days=7):
    """Rotate the log file when it exceeds max_size_mb or is older than keep_days"""
    path = Path(output_file)
    if not path.exists():
        return
    
    max_size = max_size_mb * 1024 * 1024
    now = datetime.now()
    
    # Rotate if file is too large
    if path.stat().st_size > max_size:
        archive = path.with_suffix(f".{now:%Y%m%d_%H%M%S}.bak")
        path.rename(archive)
        return
    
    # Remove entries older than keep_days
    cutoff = now - timedelta(days=keep_days)
    keep = []
    with open(path, "r") as f:
        for line in f:
            try:
                entry = json.loads(line)
                entry_time = datetime.fromisoformat(entry["timestamp"])
                if entry_time >= cutoff:
                    keep.append(line)
            except (json.JSONDecodeError, KeyError, ValueError):
                keep.append(line)
    
    if len(keep) != sum(1 for _ in open(path, "r")):
        with open(path, "w") as f:
            f.writelines(keep)

def main():
    api_key = load_api_key()
    if not api_key:
        print("ERROR: Could not find RAG_API_KEY in .env file")
        sys.exit(1)
    
    output_file = "/home/aldo/logs/okf-rag-health.jsonl"
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    
    questions = get_questions_for_run()
    current_index = load_state()
    # Show which questions we're on (0-based index of first question)
    start_idx = (current_index - QUESTIONS_PER_RUN) % len(TEST_QUESTIONS)
    
    print(f"=== OKF RAG Health Check ({datetime.now().isoformat()}) ===")
    print(f"Questions {start_idx+1}-{start_idx+QUESTIONS_PER_RUN} of {len(TEST_QUESTIONS)} (index {start_idx})\n")
    
    for question in questions:
        # Test /search (classifier + LLM)
        result = call_endpoint(question, api_key, "search")
        log_result(result, question, "search", output_file)
        
        # Test /search/raw (raw snippet only) - SAME question
        result = call_endpoint(question, api_key, "search/raw")
        log_result(result, question, "search/raw", output_file)
        
        # Small delay between requests
        time.sleep(0.3)
    
    print(f"\n=== Summary ===")
    print(f"Results logged to: {output_file}")
    print(f"Next run will start at index {(start_idx + QUESTIONS_PER_RUN) % len(TEST_QUESTIONS)}")

if __name__ == "__main__":
    main()
