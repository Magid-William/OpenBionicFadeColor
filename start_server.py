"""Start a Python HTTP server to serve the specimen page."""

import http.server
import socketserver
import os
import webbrowser
import sys
from pathlib import Path

# Port for the server
PORT = 8080
PROJECT_DIR = Path(__file__).parent

os.chdir(PROJECT_DIR)  # Change to project directory

# Set up HTTP server - just serve files from the project directory
Handler = http.server.SimpleHTTPRequestHandler
Handler.protocol_version = "HTTP/1.0"

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"\n{'='*60}")
    print(f"OpenBionicFade Specimen Server")
    print(f"{'='*60}")
    print(f"Server running at http://localhost:{PORT}/")
    print(f"\nServing files from: {PROJECT_DIR}")
    print(f"\nOpen your browser to: http://localhost:{PORT}/specimen/index.html")
    print(f"\nPress Ctrl+C to stop the server\n")
    
    # Open browser to the specimen page
    webbrowser.open(f"http://localhost:{PORT}/specimen/index.html")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        httpd.server_close()