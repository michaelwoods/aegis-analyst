Video Analysis Agent: Project Bootstrap Guide1. Project OverviewThe Video Analysis Agent (VAA) is a specialized middleware designed to bridge the gap between deterministic object detection (Frigate NVR) and probabilistic semantic understanding (Large Multimodal Models).It operates as a resilient batch process that:Ingests security events from Frigate NVR.Analyzes event snapshots using a local Vision-Language Model (VLM) running on constrained hardware (NVIDIA GTX 1060 6GB).Synthesizes narrative reports and statistics.Publishes intelligence to Home Assistant for user consumption.2. Architecture & Hardware Constraints2.1 The "Edge Intelligence" StackDetection Layer: Frigate NVR + Google Coral TPU (Real-time object identification).Semantic Layer: Ollama + NVIDIA GTX 1060 6GB (Batch narrative description).Presentation Layer: Home Assistant via MQTT (Auto-discovery).
2.2 Hardware Reality (GTX 1060 6GB)
This project is strictly optimized for a 6GB VRAM buffer.
Primary Vision Model: LLaVA v1.5 7B (Quantized Q4_K_M takes ~4.8GB).
Primary Text Model: Llama 3 8B (for report synthesis).
Fallback Model: Moondream2 1.8B.
Constraint: The agent uses a "Fail-over Inference" pattern. If the primary vision model fails, it downgrades.

3. Prerequisites
Software
Python: 3.11+
MQTT Broker: Mosquitto or similar (Integrated with Home Assistant).
Frigate NVR: v0.13+ (Accessible via HTTP).
Ollama: v0.1.30+ (Running on the host with GPU access).
Home Assistant: With MQTT Discovery enabled.
4. Installation & SetupStep 1: Clone and EnvironmentBashgit clone https://github.com/your-username/frigate-video-agent.git
cd frigate-video-agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
Step 2: Configure Ollama (Local Inference)Due to the 6GB VRAM limit, you must pull specific quantized models. Run these commands on your Ollama host:Bash# Pull the Primary Model (4-bit quantization is mandatory for 6GB cards)
ollama pull llava:7b

# Pull the Fallback Model (optimized for edge devices)
ollama pull moondream
Step 3: Configuration
Copy the template and edit your environment details.
Bash
cp config.example.yaml config.yaml
nano config.yaml

config.yaml Reference:
YAML
frigate:
  url: "http://192.168.1.50:5000"
  cameras: 
    - "front_door"

ollama:
  url: "http://localhost:11434"
  vision_model: "llava:7b"
  text_model: "llama3"
  fallback_model: "moondream"

mqtt:
  broker: "192.168.1.50"
  topic_prefix: "nvr_agent"

home_assistant:
  url: "http://192.168.1.50:8123"
  token: "eyJ0..." # For History API access
  context_entities:
    - "binary_sensor.front_door"
    - "lock.front_door"

system:
  max_catchup_hours: 48
  batch_limit: 50
  frames_per_event: 1

5. Usage
The agent publishes data via MQTT. Home Assistant will automatically discover a new device "NVR AI Agent" with a sensor `sensor.nvr_ai_digest`.

Dashboard Card (Lovelace)
Use the Markdown Card to visualize the rich text report.
Card Configuration:
YAML
type: vertical-stack
cards:
  - type: entity
    entity: sensor.nvr_ai_digest
    name: AI Scan Status
  - type: markdown
    title: Daily Security Narrative
    content: >
      {{ state_attr('sensor.nvr_ai_digest', 'daily_report') }}

7. Future Roadmap: MCP Integration
This project is architected to evolve into a Model Context Protocol (MCP) server.

Current State (Push)
Logic: Script runs -> Pushes text to HA.

Interaction: Static reading.

Future State (Pull/Interactive)
Logic: HA "Assist" (LLM) queries MCP Server -> Server invokes Frigate/Ollama -> Returns answer.

Interaction: "Hey Google, was there a delivery truck in the driveway today?"

Transition Strategy
The core classes in agent.py (FrigateClient, InferenceEngine) are decoupled from the main execution loop. To implement MCP:

Wrap FrigateClient.get_events as an MCP Resource.

Wrap InferenceEngine.analyze as an MCP Tool.

Expose via mcp-server-home-assistant.

8. Troubleshooting
Issue: requests.exceptions.ConnectionError

Fix: Ensure Ollama is running (systemctl status ollama) and binding to 0.0.0.0 if running inside Docker.

Issue: Ollama error: CUDA out of memory

Fix: The agent should auto-switch to moondream. If it fails, reduce batch_limit in config or ensure no other processes (like a desktop environment) are consuming VRAM.

Issue: Home Assistant shows "Unknown"

Fix: The sensor is only created after the first successful run. Run python agent.py manually once.

