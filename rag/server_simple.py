#!/usr/bin/env python3
"""Simple RAG API server for testing - returns basic response on root path"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

class RAGHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "message": "OKF RAG API is running",
                "docs": "/docs",
                "health": "/health"
            }).encode())
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', 8000), RAGHandler)
    print("RAG API server started on port 8000", flush=True)
    server.serve_forever()
