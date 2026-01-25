Video Analysis Agent: Project Bootstrap Guide1. Project OverviewThe Video Analysis Agent (VAA) is a specialized middleware designed to bridge the gap between deterministic object detection (Frigate NVR) and probabilistic semantic understanding (Large Multimodal Models).It operates as a resilient batch process that:Ingests security events from Frigate NVR.Analyzes event snapshots using a local Vision-Language Model (VLM) running on constrained hardware (NVIDIA GTX 1060 6GB).Synthesizes narrative reports and statistics.Publishes intelligence to Home Assistant for user consumption.2. Architecture & Hardware Constraints2.1 The "Edge Intelligence" StackDetection Layer: Frigate NVR + Google Coral TPU (Real-time object identification).Semantic Layer: Ollama + NVIDIA GTX 1060 6GB (Batch narrative description).Presentation Layer: Home Assistant (Dashboard visualization).2.2 Hardware Reality (GTX 1060 6GB)This project is strictly optimized for a 6GB VRAM buffer.Primary Model: LLaVA v1.5 7B (Quantized Q4_K_M takes ~4.8GB).Fallback Model: Moondream2 1.8B (Takes ~1.6GB).Constraint: The agent uses a "Fail-over Inference" pattern. If the 7B model causes an Out-Of-Memory (OOM) error, the system automatically degrades to the 1.8B model to ensure reporting continuity.3. PrerequisitesSoftwarePython: 3.11+Container Runtime: Docker & Docker Compose (Recommended)Frigate NVR: v0.13+ (Accessible via HTTP)Ollama: v0.1.30+ (Running on the host with GPU access)Home Assistant: With "Advanced Mode" enabled for Long-Lived Access Tokens.Hardware DriversNVIDIA Container Toolkit (configured to allow Docker to pass through the GPU).4. Installation & SetupStep 1: Clone and EnvironmentBashgit clone https://github.com/your-username/frigate-video-agent.git
cd frigate-video-agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
Step 2: Configure Ollama (Local Inference)Due to the 6GB VRAM limit, you must pull specific quantized models. Run these commands on your Ollama host:Bash# Pull the Primary Model (4-bit quantization is mandatory for 6GB cards)
ollama pull llava:7b

# Pull the Fallback Model (optimized for edge devices)
ollama pull moondream
Step 3: ConfigurationCopy the template and edit your environment details.Bashcp config.example.yaml config.yaml
nano config.yaml
config.yaml Reference:YAMLfrigate:
  url: "http://192.168.1.50:5000"
  # Optional: Filter specific cameras or zones
  cameras: 
    - "front_door"
  zones:
    - "driveway"

ollama:
  url: "http://localhost:11434"
  model: "llava:7b"
  fallback_model: "moondream" # Critical for GTX 1060 stability

home_assistant:
  url: "http://192.168.1.50:8123"
  token: "eyJ0..." # Long-Lived Access Token
  sensor_entity: "sensor.frigate_ai_digest"

system:
  max_catchup_hours: 48 # Safety window
  batch_limit: 50       # Prevent thermal throttling on older GPUs
5. UsageManual Execution (Testing)Run the agent manually to verify connectivity and inference speed.Bashpython agent.py
Check agent.log for "Inference successful" messages.Automated Execution (Cron)To run every morning at 6:00 AM:Bashcrontab -e
# Add the following line:
0 6 * * * /path/to/frigate-video-agent/venv/bin/python /path/to/frigate-video-agent/agent.py >> /var/log/frigate_agent.log 2>&1
Docker Deployment (Production)The included Dockerfile passes the GPU through to the Python runtime.Bashdocker-compose up -d
6. Home Assistant IntegrationThe agent pushes data via the REST API. You do not need to configure a sensor in configuration.yaml. The agent will create/update sensor.frigate_ai_digest automatically.Dashboard Card (Lovelace)Use the Markdown Card to visualize the rich text report.Card Configuration:YAMLtype: vertical-stack
cards:
  - type: entity
    entity: sensor.frigate_ai_digest
    name: AI Scan Status
  - type: markdown
    title: Security Events (Last 24h)
    content: >
      ## 📊 Daily Summary
      {% set stats = state_attr('sensor.frigate_ai_digest', 'statistics') %}
      Total Events: {{ state_attr('sensor.frigate_ai_digest', 'total_events_scanned') }}
      

| Object | Count |
| :--- | :--- |
      {% for label, count in stats.items() %}

| {{ label|capitalize }} | {{ count }} |
      {% endfor %}

      ## 📝 Event Log
      {% set events = state_attr('sensor.frigate_ai_digest', 'events') %}
      {% if events %}
        {% for event in events %}
        **{{ event.time }}** • *{{ event.camera|replace('_', ' ')|title }}*
        > {{ event.description }}
        
        ---
        {% endfor %}
      {% else %}
        No significant events detected.
      {% endif %}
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

