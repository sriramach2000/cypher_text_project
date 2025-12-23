#!/usr/bin/env python3
"""
Combined HTTP server for RSA Cryptosystem
Serves both the HTML app and semantic analysis API on port 80
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
from pathlib import Path

# Import semantic analyzer
try:
    from semantic_analysis import SemanticAnalyzer
    analyzer = SemanticAnalyzer()
    SPACY_AVAILABLE = True
    print("spaCy semantic analysis loaded")
except Exception as e:
    print(f"spaCy not available, using fallback: {e}")
    analyzer = None
    SPACY_AVAILABLE = False

class CombinedHandler(BaseHTTPRequestHandler):
    """HTTP handler for RSA app + semantic analysis"""

    def do_GET(self):
        """Handle GET requests - serve HTML and static files"""
        if self.path == '/' or self.path == '/index.html':
            self.serve_file('rsa_cryptosystem_emoji_safe.html', 'text/html')
        elif self.path.endswith('.html'):
            self.serve_file(self.path[1:], 'text/html')
        elif self.path.endswith('.js'):
            self.serve_file(self.path[1:], 'application/javascript')
        elif self.path.endswith('.css'):
            self.serve_file(self.path[1:], 'text/css')
        else:
            # Health check endpoint
            if self.path == '/health':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "healthy", "spacy": SPACY_AVAILABLE}).encode())
            else:
                self.send_error(404)

    def do_POST(self):
        """Handle POST requests - semantic analysis API"""
        if self.path == '/analyze':
            self.handle_analyze()
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def serve_file(self, filename, content_type):
        """Serve a file from the app directory"""
        app_dir = Path(__file__).parent
        file_path = app_dir / filename

        if not file_path.exists():
            self.send_error(404, f"File not found: {filename}")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # If serving the HTML, update the semantic server URL to use same origin
            if filename == 'rsa_cryptosystem_emoji_safe.html':
                content = content.replace(
                    "http://localhost:8081/analyze",
                    "/analyze"
                )

            self.send_response(200)
            self.send_header('Content-type', f'{content_type}; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except Exception as e:
            self.send_error(500, str(e))

    def handle_analyze(self):
        """Handle semantic analysis requests"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            text = data.get('text', '')

            if not text:
                self.send_error(400, "No text provided")
                return

            if analyzer and SPACY_AVAILABLE:
                result = analyzer.analyze_text(text)
            else:
                # Fallback - return basic sentence splitting
                result = self.fallback_analyze(text)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))

    def fallback_analyze(self, text):
        """Simple fallback when spaCy is not available"""
        import re
        sentences = re.findall(r'[^.!?]+[.!?]+', text)
        # Capture trailing text
        if sentences:
            last_match = sentences[-1]
            last_index = text.rfind(last_match) + len(last_match)
            remainder = text[last_index:].strip()
            if remainder:
                sentences.append(remainder)
        else:
            sentences = [text]

        return {
            "segments": [
                {"text": s.strip(), "semantic_type": "statement", "importance": 0.5}
                for s in sentences if s.strip()
            ],
            "sentence_count": len(sentences)
        }

    def log_message(self, format, *args):
        """Custom logging"""
        print(f"[{self.log_date_time_string()}] {format % args}")

def main():
    port = int(os.environ.get('PORT', 80))
    server_address = ('', port)

    print(f"Starting RSA Cryptosystem server on port {port}...")
    print(f"spaCy semantic analysis: {'enabled' if SPACY_AVAILABLE else 'fallback mode'}")

    httpd = HTTPServer(server_address, CombinedHandler)

    print(f"Server running at http://0.0.0.0:{port}")
    print("Press Ctrl+C to stop")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
        httpd.server_close()

if __name__ == '__main__':
    main()
