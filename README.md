# Aegis Analyst for Frigate NVR

A resilient, edge-optimized middleware that bridges the gap between **Frigate NVR**'s object detection and **Local LLMs** (via Ollama) to provide rich, narrative summaries of security events to **Home Assistant**.

## 🚀 Key Features

*   **Edge Optimized:** Designed specifically for consumer hardware (e.g., NVIDIA GTX 1060 6GB).
*   **Fail-Over Inference:** Automatically switches from a high-quality 7B model (LLaVA) to a lightweight 1.8B model (Moondream) if VRAM is exhausted, ensuring continuous operation.
*   **Home Assistant Integration:** Automatically discovered via MQTT, pushing a daily "AI Digest" and granular event statistics.
*   **Batch Processing:** Intelligently batches requests to prevent thermal throttling and maintain system stability.
*   **Context Aware:** Correlates visual events with Home Assistant sensor data (e.g., "Person detected" + "Door opened").

## 🛠️ Architecture

```mermaid
graph TD
    subgraph Edge_Infrastructure [Edge Infrastructure]
        Frigate[Frigate NVR]
        HA[Home Assistant]
        Ollama[Ollama LLM Server]
    end

    subgraph Aegis_Analyst [Aegis Analyst Agent]
        direction TB
        FC[FrigateClient]
        IE[InferenceEngine]
        HC[HomeAssistantClient]
        SA[SecurityAnalyst]
        MP[MqttPublisher]
    end

    Frigate -- Events/Images --> FC
    FC -- Image Data --> IE
    IE -- Vision Inference Request --> Ollama
    Ollama -- Visual Description --> IE
    
    FC -- Event Metadata --> HC
    HC -- Sensor History Request --> HA
    HA -- Context Data --> HC
    
    IE & HC -- Enriched Event --> SA
    SA -- Text Synthesis Request --> Ollama
    Ollama -- Daily Report --> SA
    
    SA -- Publish Run --> MP
    MP -- MQTT Discovery/State --> HA
```

### 🧠 AI Inference Pipeline

```mermaid
graph LR
    Input[Frigate Event] --> Vision[Vision LLM]
    Vision --> |Visual Context| Synthesis{Text LLM}
    HA[HA Sensor History] --> |Temporal Context| Synthesis
    Synthesis --> Output[Daily Security Narrative]
    
    style Vision fill:#f9f,stroke:#333,stroke-width:2px
    style Synthesis fill:#bbf,stroke:#333,stroke-width:2px
```

1.  **Perception:** [Frigate NVR](https://frigate.video/) detects objects. The agent retrieves visual evidence using a **robust fallback strategy** (Snapshot -> Video Frame -> Thumbnail) and validates the image format (supports JPEG, PNG, WebP).
2.  **Analysis:** A Vision LLM (e.g., LLaVA) describes the scene.
3.  **Investigation:** The agent queries Home Assistant's History API to correlate visual events with sensor data.
4.  **Reporting:** A Text LLM (e.g., Llama 3) synthesizes a dense, narrative Daily Report.
5.  **Presentation:** Results are published via **MQTT** as granular sensors for easy graphing and dashboarding.

## 📋 Prerequisites

*   **Inference Backend (Ollama):**
    *   NVIDIA GPU (Recommended: 6GB+ VRAM).
    *   Ollama (v0.1.30+) running on host or in a separate container with GPU access.
*   **Agent Service:**
    *   Docker & Docker Compose.
    *   Frigate NVR (v0.13+).

### 🖥️ Hardware Constraints (Example: GTX 1060 6GB)
This project is optimized for edge hardware with limited VRAM.
*   **Primary Vision Model:** `llava:7b` (Quantized Q4_K_M takes ~4.8GB VRAM).
*   **Fallback Model:** `moondream` (Takes ~1.6GB VRAM).
*   **Fail-over Pattern:** If the primary model causes an Out-Of-Memory (OOM) error, the system automatically degrades to the fallback model to ensure reporting continuity.

## ⚙️ Installation & Setup

### 1. Prepare Ollama
Run these commands on your host machine to pull the required models:

```bash
# Vision Model
ollama pull llava:7b

# Analyst Model
ollama pull llama3

# Fallback Model (Edge optimized)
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
    *   `vision_model`: e.g., `llava:7b`
    *   `text_model`: e.g., `llama3`
    *   `fallback_model`: e.g., `moondream`
*   **MQTT Broker:** e.g., `192.168.1.50`
*   **Home Assistant:**
    *   `context_entities`: List of sensors (e.g., `binary_sensor.front_door`) to query for historical context.

### 3. Deploy via Docker
Start the agent container using the production profile:

```bash
docker compose --profile prod up -d
```

### 4. Automation (Optional)
To run the agent on a schedule (e.g., every hour) without Docker, you can use **Cron**:

```bash
# Example: Run every hour
0 * * * * /path/to/aegis-analyst/.venv/bin/python /path/to/aegis-analyst/agent.py >> /var/log/aegis_analyst.log 2>&1
```

## 📊 Home Assistant Dashboard
The agent uses **MQTT Discovery** to automatically create devices and entities.

![Aegis Analyst Dashboard](docs/screenshot.png)

### Key Sensors
*   `sensor.aegis_analyst_status`: Current operational state.
*   `sensor.aegis_analyst_daily_security_report`: Full narrative summary in its `content` attribute.
*   `sensor.aegis_analyst_[label]_count`: Individual count sensors for each object type.

### Lovelace Card Example
Visualize the report using a **Vertical Stack** card:

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - entity: sensor.aegis_analyst_status
        name: Status
      - entity: sensor.aegis_analyst_bird_count
        name: Birds Detected
      - entity: sensor.aegis_analyst_car_count
        name: Cars Detected
      - entity: sensor.aegis_analyst_person_count
        name: People Detected
  - type: markdown
    title: Daily Security Briefing
    content: |
      {{ state_attr('sensor.aegis_analyst_daily_security_report', 'content') }}
```

## 🧑‍💻 Development

We use a `Makefile` to enforce quality standards.

```bash
make install   # Setup environment
make lint      # Run Ruff linter
make type-check# Run MyPy
make test      # Run all tests
make check     # Run all of the above
```

## 🛠️ Troubleshooting

*   **`requests.exceptions.ConnectionError`**: Ensure Ollama is running and binding to `0.0.0.0` if the agent is running inside Docker.
*   **`Ollama error: CUDA out of memory`**: The agent should auto-switch to `moondream`. If it still fails, reduce `batch_limit` in `config.yaml`.
*   **Home Assistant shows "Unknown"**: The sensors are only created after the first successful run.

## 🤝 Contributing
1.  Fork the repository.
2.  Create a feature branch (`git checkout -b feature/amazing-feature`).
3.  Commit your changes.
4.  Run tests (`make check`).
5.  Open a Pull Request.

## 📄 License
MIT License - Copyright (c) 2026 Michael Woods