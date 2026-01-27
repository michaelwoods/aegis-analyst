import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


class MockServicesHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Frigate: Get Reviews
        if self.path.startswith("/api/review?") or self.path == "/api/review":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            response = [
                {
                    "id": "rev_1",
                    "severity": "alert",
                    "camera": "front_door",
                    "start_time": time.time() - 3600,
                    "data": {"objects": ["person"]}
                }
            ]
            self.wfile.write(json.dumps(response).encode())
            return

        # Frigate: Get Review Snapshot
        if "/thumbnail.jpg" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.end_headers()
            with open("tests/integration/dummy.jpg", "rb") as f:
                self.wfile.write(f.read())
            return

        # Frigate: Get Review Preview
        if "/preview" in self.path and "/api/review/" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "image/gif")
            self.end_headers()
            # Valid 1x1 GIF magic bytes
            self.wfile.write(b"GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")
            return

        # Frigate: Get Events
        if self.path.startswith("/api/events") and "snapshot.jpg" not in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            response = [
                {
                    "id": "evt_1",
                    "label": "person",
                    "camera": "front_door",
                    "start_time": time.time() - 3600,
                }
            ]
            self.wfile.write(json.dumps(response).encode())
            return

        # Frigate: Get Snapshot (including timestamp-based for GIFs)
        if "/snapshot.jpg" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.end_headers()
            with open("tests/integration/dummy.jpg", "rb") as f:
                self.wfile.write(f.read())
            return

        # Home Assistant: History
        if "/api/history/period" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            # Return context: Door opened recently
            response = [
                [
                    {
                        "entity_id": "binary_sensor.front_door",
                        "state": "on",
                        "last_changed": "2026-01-24T12:00:00+00:00",
                    }
                ]
            ]
            self.wfile.write(json.dumps(response).encode())
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        # Frigate: Set sub_label or description
        if "/api/events/" in self.path and ("/sub_label" in self.path or "/description" in self.path):
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len)
            
            # Store for verification in tests (via a global or shared state if needed, 
            # but for now we just return 200)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True}).encode())
            return

        # Ollama: Generate
        if "/api/generate" in self.path:
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len)
            data = json.loads(body)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            prompt = data.get("prompt", "")

            # Simple mock logic
            if "Describe" in prompt:
                response_text = "A person in a blue shirt standing near the door."
            elif (
                "Security Analyst" in prompt
            ):  # The system prompt for report generation
                response_text = "**Summary**: A person was seen at the front door. The door was opened shortly after."
            else:
                response_text = "Mock analysis complete."

            self.wfile.write(json.dumps({"response": response_text}).encode())
            return

        self.send_response(404)
        self.end_headers()


class MockServer:
    def __init__(self, port=8000):
        self.server = HTTPServer(("0.0.0.0", port), MockServicesHandler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.daemon = True

    def start(self):
        print(f"Mock Server starting on port {self.server.server_address[1]}...")
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


if __name__ == "__main__":
    # For manual testing
    s = MockServer(9000)
    s.start()
    while True:
        time.sleep(1)
