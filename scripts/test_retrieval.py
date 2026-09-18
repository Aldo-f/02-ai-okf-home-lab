#!/usr/bin/env python3
"""Test retrieval quality with different configurations."""

import sys
import os
sys.path.insert(0, '/home/aldo/dev/02-ai-okf-home-lab/rag')

from rag_query import OKFRAGPipeline
import json

# Test questions
DOMAIN_QUESTIONS = [
    "How to restart Jellyfin?",
    "What is the default port for Traefik?",
    "How to add a new Docker service?",
    "How to backup Nextcloud?",
    "What is the home-lab IP range?",
    "How to enable hardware transcoding in Jellyfin?",
    "Where are the Docker Compose files stored?",
    "How to update the home-lab software?",
    "What is the Jellyfin health-check command?",
    "How to configure Traefik middleware?",
]

OFF_TOPIC_QUESTIONS = [
    "What is the weather today?",
    "How do I bake a chocolate cake?",
    "Who is the president of the United States?",
    "What is the capital of France?",
]

def run_test(pipeline, questions, k=3, name="test"):
    """Run test and return stats."""
    results = []
    for q in questions:
        r = pipeline.query(q, k=k)
        if r and "error" not in r[0]:
            top_relevance = r[0].get("relevance_score", 0)
            top_path = r[0].get("metadata", {}).get("path", "unknown")
            results.append({
                "question": q,
                "top_relevance": top_relevance,
                "top_path": top_path,
                "all_sources": [(x["metadata"]["path"], x["relevance_score"]) for x in r]
            })
        else:
            results.append({"question": q, "error": "no results"})
    return results

def evaluate_results(domain_results, off_topic_results):
    """Print evaluation."""
    print(f"\n{'='*60}")
    print("DOMAIN QUESTIONS")
    print(f"{'='*60}")
    total = 0
    for r in domain_results:
        if "error" not in r:
            rel = r["top_relevance"]
            total += rel
            status = "✅" if rel > 0.5 else "⚠️" if rel > 0.4 else "❌"
            print(f"  {status} {rel:.3f} | {r['top_path'][:60]}")
            print(f"      Q: {r['question']}")
    avg = total / len(domain_results) if domain_results else 0
    print(f"\n  Average relevance: {avg:.3f}")
    
    print(f"\n{'='*60}")
    print("OFF-TOPIC QUESTIONS")
    print(f"{'='*60}")
    total = 0
    for r in off_topic_results:
        if "error" not in r:
            rel = r["top_relevance"]
            total += rel
            status = "❌" if rel > 0.4 else "⚠️" if rel > 0.3 else "✅"
            print(f"  {status} {rel:.3f} | {r['top_path'][:60]}")
            print(f"      Q: {r['question']}")
    avg = total / len(off_topic_results) if off_topic_results else 0
    print(f"\n  Average relevance: {avg:.3f}")

if __name__ == "__main__":
    print("Loading pipeline...")
    pipeline = OKFRAGPipeline("/home/aldo/dev/02-ai-okf-home-lab")
    print(f"Documents: {len(pipeline.documents)}, Index: {pipeline.index.ntotal if pipeline.index else 'None'}")
    
    print("\nRunning tests...")
    domain_results = run_test(pipeline, DOMAIN_QUESTIONS, k=3, name="domain")
    off_topic_results = run_test(pipeline, OFF_TOPIC_QUESTIONS, k=3, name="off_topic")
    
    evaluate_results(domain_results, off_topic_results)