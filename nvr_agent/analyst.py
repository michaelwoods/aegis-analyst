from typing import Any

from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM

from nvr_agent.config import OllamaConfig


class SecurityAnalyst:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.llm = OllamaLLM(base_url=config.url, model=config.text_model)

        self.summary_prompt = PromptTemplate(
            input_variables=["events_json"],
            template="""
            You are a professional Security Analyst for a smart home. 
            Below is a JSON list of security events detected by cameras, enriched with Home Assistant sensor context.
            
            EVENTS:
            {events_json}
            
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

    def generate_report(self, events: list[dict[str, Any]]) -> str:
        """
        Synthesize a final report from a list of enriched events.
        """
        import json

        events_json = json.dumps(events, indent=2)

        try:
            response = self.chain.invoke({"events_json": events_json})
            return response.strip()
        except Exception as e:
            return f"Error generating security report: {e}"
