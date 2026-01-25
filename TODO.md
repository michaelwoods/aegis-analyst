# Project Roadmap: Agentic Rearchitecture

## Phase 1: Foundation & Dependencies
- [ ] Update `requirements.txt` with `langchain`, `langchain-community`.
- [ ] Switch testing framework to `pytest`.
- [ ] Refactor `config.py` and `config.example.yaml` to support:
    - `context_entities`: List of HA entities to query for context (e.g., locks, doors).
    - `report_model`: Name of the text LLM for summary generation (e.g., `llama3`).

## Phase 2: Core Components
- [ ] **Home Assistant Client (`nvr_agent/ha_client.py`)**
    - Implement `HomeAssistantClient` to query the History API.
    - Method `get_history(entity_id, start_time, end_time)` to fetch state changes.
- [ ] **Analyst Agent (`nvr_agent/analyst.py`)**
    - Implement `SecurityAnalyst` class using LangChain.
    - Create prompt templates for:
        - "Event Correlation" (Vision + HA History).
        - "Daily Summary" (Aggregating all events).
- [ ] **Inference Engine Update**
    - Ensure `InferenceEngine` returns structured data suitable for the Analyst.
    - [ ] Implement **Multi-frame analysis**: Allow fetching multiple snapshots (start, middle, end of event) for complex events to improve context.

## Phase 3: Orchestration (`agent.py`)
- [ ] Refactor the main loop to follow the "Perception -> Investigation -> Reporting" pipeline:
    1.  **Perception:** Frigate detects -> Vision LLM describes snapshot(s).
    2.  **Investigation:** Agent queries HA History for relevant sensors during the event window.
    3.  **Aggregation:** Collect all enriched events.
    4.  **Reporting:** Text LLM generates the "Daily Digest" with stats and narrative.
    5.  **Publishing:** Send the final report to MQTT.

## Phase 4: Testing & Verification
- [ ] Update Unit Tests (`tests/`) to mock HA History and LangChain components.
- [ ] Create an Integration Test simulating a full event cycle.
- [ ] **Reasoning Verification:** Verify that the Analyst Agent correctly correlates visual data with HA sensor states in the final report.
