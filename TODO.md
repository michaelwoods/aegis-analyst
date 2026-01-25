# Project Roadmap: Agentic Rearchitecture

## Phase 1: Foundation & Dependencies (Completed)
- [x] Update `requirements.txt` with `langchain`, `langchain-community`.
- [x] Switch testing framework to `pytest`.
- [x] Refactor `config.py` and `config.example.yaml` to support:
    - `context_entities`: List of HA entities to query for context (e.g., locks, doors).
    - `report_model`: Name of the text LLM for summary generation (e.g., `llama3`).

## Phase 2: Core Components (Completed)
- [x] **Home Assistant Client (`nvr_agent/ha_client.py`)**
    - Implement `HomeAssistantClient` to query the History API.
    - Method `get_history(entity_id, start_time, end_time)` to fetch state changes.
- [x] **Analyst Agent (`nvr_agent/analyst.py`)**
    - Implement `SecurityAnalyst` class using LangChain (LCEL).
    - Create prompt templates for "Daily Summary".
- [x] **Inference Engine Update**
    - [x] Ensure `InferenceEngine` returns structured data suitable for the Analyst.
    - [x] Implement **Multi-frame analysis**: Allow fetching multiple snapshots (start, middle, end of event) for complex events to improve context.

## Phase 3: Orchestration (`agent.py`) (Completed)
- [x] Refactor the main loop to follow the "Perception -> Investigation -> Reporting" pipeline:
    1.  **Perception:** Frigate detects -> Vision LLM describes snapshot(s).
    2.  **Investigation:** Agent queries HA History for relevant sensors during the event window.
    3.  **Aggregation:** Collect all enriched events.
    4.  **Reporting:** Text LLM generates the "Daily Digest" with stats and narrative.
    5.  **Publishing:** Send the final report to MQTT.

## Phase 4: Testing & Verification (In Progress)
- [x] Update Unit Tests (`tests/`) to mock HA History and LangChain components.
- [ ] **Integration Test:** Create a Docker-based integration test (`tests/integration/`) that spins up the agent against mock services to verify the full end-to-end flow.
- [ ] **Reasoning Verification:** Manually verify (or script) that the Analyst Agent correctly correlates visual data with HA sensor states in the final report.

## Phase 5: Refinement & Optimization
- [ ] **Prompt Tuning:** Refine the `SecurityAnalyst` prompt to reduce hallucinations and improve report formatting.
- [ ] **Performance:** Profile the agent to ensure it runs within the target timeframe on edge hardware.
- [ ] **Robustness:** Add retry logic for MQTT connection drops and transient HA API errors.