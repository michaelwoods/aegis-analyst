# Aegis Analyst for Frigate NVR

A resilient, edge-optimized middleware that bridges the gap between **Frigate NVR**'s object detection and **Local LLMs** (via Ollama) to provide rich, narrative summaries of security events to **Home Assistant**.

## 🚀 Key Features

*   **Edge Optimized:** Designed specifically for consumer hardware (e.g., NVIDIA GTX 1060 6GB).
*   **Fail-Over Inference:** Automatically switches from a high-quality 7B model (LLaVA) to a lightweight 1.8B model (Moondream) if VRAM is exhausted, ensuring continuous operation.
*   **Home Assistant Integration:** Automatically discovered via MQTT, pushing a daily "AI Digest" and event logs to a sensor.
*   **Batch Processing:** intelligently batches requests to prevent thermal throttling and maintain system stability.

## 🛠️ Architecture

1.  **Perception:** [Frigate NVR](https://frigate.video/) detects objects. The agent retrieves visual evidence using a **robust fallback strategy** (Snapshot -> Video Frame -> Thumbnail) and validates the image format (supports JPEG, PNG, WebP).
2.  **Analysis:** A Vision LLM (e.g., LLaVA) describes the scene.
3.  **Investigation:** The agent queries Home Assistant's History API to correlate visual events with sensor data (e.g., "Person detected" + "Door opened").
4.  **Reporting:** A Text LLM (e.g., Llama 3) synthesizes a dense, narrative Daily Report.
5.  **Presentation:** Results are published via **MQTT** as granular sensors for easy graphing and dashboarding.

## 📋 Prerequisites

*   **Inference Backend (Ollama):**
    *   NVIDIA GPU (Recommended: 6GB+ VRAM).
    *   Ollama (v0.1.30+) running on host or in a separate container with GPU access.
*   **Agent Service:**
    *   Docker & Docker Compose.
    *   Frigate NVR (v0.13+).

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
git clone https://github.com/your-username/aegis-analyst.git
cd aegis-analyst
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
```

Edit `config.yaml` to match your network environment:
*   **Frigate URL:** e.g., `http://192.168.1.50:5000`
*   **Ollama:**
    *   `vision_model`: e.g., `llava:7b` (for image analysis)
    *   `text_model`: e.g., `llama3` (for report generation)
    *   `fallback_model`: e.g., `moondream` (for edge devices)
*   **MQTT Broker:** e.g., `192.168.1.50` (Ensure MQTT integration is enabled in Home Assistant).
*   **Home Assistant:**
    *   `context_entities`: List of sensors (e.g., `binary_sensor.front_door`) to query for historical context.

### 3. Deploy via Docker
Start the agent container using the production profile:

```bash
docker compose --profile prod up -d
```

## 📊 Home Assistant Dashboard
The agent uses **MQTT Discovery** to automatically create devices and entities.

### Key Sensors
*   `sensor.aegis_analyst_status`: Current operational state (e.g., "Processed 50 events").
*   `sensor.aegis_analyst_daily_report`: Contains the full narrative summary in its `content` attribute.
*   `sensor.aegis_analyst_stat_[label]`: Individual count sensors for each object type (e.g., `sensor.aegis_analyst_stat_person`).

### Lovelace Card Example
Visualize the report using a **Markdown Card**:

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - entity: sensor.aegis_analyst_status
        name: Status
      - entity: sensor.aegis_analyst_stat_person
        name: People Detected
  - type: markdown
    title: Daily Security Briefing
    content: >
      {{ state_attr('sensor.aegis_analyst_daily_report', 'content') }}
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
*   `aegis_analyst/`: Core logic packages (Frigate Client, Inference Engine, Publisher).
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
