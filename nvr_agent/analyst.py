from typing import Any

from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM

from nvr_agent.config import OllamaConfig


class SecurityAnalyst:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.llm = OllamaLLM(base_url=config.url, model=config.text_model)

        self.summary_prompt = PromptTemplate(
            input_variables=["events_text"],
            template="""
            You are a professional Security Analyst for a smart home. 
            Below is a log of security events detected by cameras today.
            
            EVENT LOG:
            {events_text}
            
            YOUR TASK:
            1. Provide a concise, narrative summary of the day's activity.
            2. Extract key statistics (number of people, cars, etc.).
            3. Highlight interesting facts or potential security concerns (e.g., "A fox was seen", "The front door was opened right after a person arrived").
            4. Use a professional yet conversational tone.
            5. STRICTLY FORBIDDEN: Do not provide recommendations (e.g., "I recommend setting up alerts"), generic advice (e.g., "monitor the footage"), or ask for further instructions. Just report the facts.
            
            FORMAT:
            - **Summary**: (General overview)
            - **Statistics**: (Bullet points)
            - **Key Findings**: (Interesting observations)
            """,
        )
        self.chain = self.summary_prompt | self.llm

    def _format_events_to_text(self, events: list[dict[str, Any]]) -> str:
        """
        Convert list of event dicts into a token-efficient text format.
        Format: [Time] Camera: Label - Description {Context}
        """
        lines = []
        for e in events:
            # Parse context if available
            context_str = ""
            if e.get("context"):
                # Simplified context representation
                active_context = []
                for entity, history in e["context"].items():
                    # Just grab the state if it changed
                    if history:
                        active_context.append(f"{entity.split('.')[-1]}={history[0].get('state')}")
                if active_context:
                    context_str = f" [Ctx: {', '.join(active_context)}]"

            line = f"- [{e.get('time_str')}] {e.get('event', {}).get('camera')}: {e.get('event', {}).get('label')} - {e.get('description')}{context_str}"
            lines.append(line)
        
        return "\n".join(lines)

    def generate_report(self, events: list[dict[str, Any]]) -> str:
        """
        Synthesize a final report from a list of enriched events.
        """
        events_text = self._format_events_to_text(events)

        try:
            response = self.chain.invoke({"events_text": events_text})
            return response.strip()
        except Exception as e:
            return f"Error generating security report: {e}"
