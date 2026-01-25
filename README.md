# Video Analysis Agent (VAA) for Frigate NVR

A resilient, edge-optimized middleware that bridges the gap between **Frigate NVR**'s object detection and **Local LLMs** (via Ollama) to provide rich, narrative summaries of security events to **Home Assistant**.

## 🚀 Key Features

*   **Edge Optimized:** Designed specifically for consumer hardware (e.g., NVIDIA GTX 1060 6GB).
*   **Fail-Over Inference:** Automatically switches from a high-quality 7B model (LLaVA) to a lightweight 1.8B model (Moondream) if VRAM is exhausted, ensuring continuous operation.
*   **Home Assistant Integration:** Automatically discovered via MQTT, pushing a daily "AI Digest" and event logs to a sensor.
*   **Batch Processing:** intelligently batches requests to prevent thermal throttling and maintain system stability.

## 🛠️ Architecture

The stack consists of three main layers:
1.  **Detection:** [Frigate NVR](https://frigate.video/) identifies objects (Person, Car, Dog) in real-time.
2.  **Analysis:** The **VAA** (this project) ingests events, retrieves snapshots, and queries [Ollama](https://ollama.com/) for a semantic description.
3.  **Presentation:** Results are published to [Home Assistant](https://www.home-assistant.io/) for visualization.

## 📋 Prerequisites

*   **Hardware:**
    *   NVIDIA GPU (Recommended: 6GB+ VRAM).
    *   Drivers: NVIDIA Container Toolkit configured for Docker.
*   **Software:**
    *   Docker & Docker Compose.
    *   Frigate NVR (v0.13+).
    *   Ollama (v0.1.30+).

## ⚙️ Installation & Setup

### 1. Prepare Ollama
Run these commands on your host machine to pull the required models:

```bash
# Primary Model (Higher quality, needs ~4.8GB VRAM)
ollama pull llava:7b

# Fallback Model (Edge optimized, needs ~1.6GB VRAM)
ollama pull moondream
```

### 2. Clone & Configure
Clone the repository and set up your environment:

```bash
git clone https://github.com/your-username/nvr-agent.git
cd nvr-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
```

Edit `config.yaml` to match your network environment:
*   **Frigate URL:** e.g., `http://192.168.1.50:5000`
*   **Ollama URL:** e.g., `http://host.docker.internal:11434` (if running in Docker)
*   **MQTT Broker:** e.g., `192.168.1.50` (Ensure MQTT integration is enabled in Home Assistant).

### 3. Deploy via Docker
Start the agent container.

> **Note:** Ensure you have uncommented the GPU deployment section in `docker-compose.yml` if running on a GPU host.

```bash
docker compose up -d
```

## 📊 Home Assistant Dashboard
The agent uses **MQTT Discovery** to automatically create the device and entities in Home Assistant. Look for "NVR AI Agent" in your Devices list.

The main sensor is `sensor.nvr_ai_digest`. You can visualize events using a **Markdown Card** in Lovelace:

```yaml
type: vertical-stack
cards:
  - type: entity
    entity: sensor.nvr_ai_digest
    name: AI Scan Status
  - type: markdown
    title: Security Events (Last 24h)
    content: >
      ## 📝 Event Log
      {% set events = state_attr('sensor.nvr_ai_digest', 'events') %}
      {% if events %}
        {% for event in events %}
        **{{ event.time }}** • *{{ event.camera|replace('_', ' ')|title }}*
        > {{ event.description }}
        
        ---
        {% endfor %}
      {% else %}
        No significant events detected.
      {% endif %}
```

## 🧑‍💻 Development

### Environment
We use a Docker-based workflow to ensure consistency.

```bash
# Build the image
docker compose build

# Run unit tests
docker compose run --rm agent python3 -m unittest discover tests
```

### Project Structure
*   `agent.py`: Main entry point and orchestration loop.
*   `nvr_agent/`: Core logic packages (Frigate Client, Inference Engine, Publisher).
*   `tests/`: Unit tests mirroring the package structure.
*   `AGENTS.md`: Documentation on internal agent architecture and patterns.

## 🤝 Contributing
1.  Fork the repository.
2.  Create a feature branch (`git checkout -b feature/amazing-feature`).
3.  Commit your changes.
4.  Run tests to ensure no regressions.
5.  Open a Pull Request.

## 📄 License
MIT License
