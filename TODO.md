# Project Roadmap: Agentic Rearchitecture & Robustness

## Phase 1: Foundation & Dependencies (Completed)
- [x] Update `requirements.txt` with `langchain`, `langchain-community`.
- [x] Switch testing framework to `pytest`.
- [x] Refactor `config.py` and `config.example.yaml` to support new architecture.

## Phase 2: Core Components (Completed)
- [x] **Home Assistant Client (`nvr_agent/ha_client.py`)** (REST API)
- [x] **Analyst Agent (`nvr_agent/analyst.py`)** (LangChain LCEL)
- [x] **Inference Engine Update** (Multi-frame support)

## Phase 3: Orchestration (Completed)
- [x] Refactor `agent.py` to implement the Perception -> Investigation -> Reporting pipeline.
- [x] Implement MQTT Publishing with Auto-Discovery.

## Phase 4: Testing & Verification (Completed)
- [x] Unit Tests (`tests/`) mocking HA, LangChain, and Frigate.
- [x] Integration Test (`tests/integration/`) simulating full pipeline.

## Phase 5: Correctness & Automation (Completed)
- [x] **Automation:** Create a `Makefile` to enforce a standard "Check Loop" (Lint + Type Check + Test).
- [x] **Robustness:** Replace `print()` with structured `logging`.
- [x] **Failure Handling:** Harden `HomeAssistantClient` with retry logic (`tenacity`).
- [ ] **Type Safety:** Introduce Pydantic models for `EnrichedEvent` to replace raw dictionaries. (Deferred to Phase 6)

## Phase 6: Refinement & Optimization
- [ ] **Prompt Tuning:** Refine the `SecurityAnalyst` prompt.
- [ ] **Performance:** Profile the agent on edge hardware.
- [ ] **Type Safety:** Strict Pydantic models for internal data flow.
