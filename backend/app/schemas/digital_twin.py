from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class DigitalTwin(BaseModel):
    persona: str = Field(description="Description of the customer's background and general profile.")
    goal: str = Field(description="The primary objective the customer wanted to achieve.")
    intent: str = Field(description="The specific intent expressed during the call.")
    emotion: str = Field(description="Customer's emotional state (e.g., frustrated, neutral, confused, angry).")
    language: str = Field(description="Language or code-mixed style (e.g., Hindi-English, English, etc.).")
    speaking_style: str = Field(description="Style of speech (e.g., fast, interrupted, polite, aggressive).")
    known_information: List[str] = Field(description="Information the customer possesses (e.g., order ID, phone number).")
    unknown_information: List[str] = Field(description="Information the customer does not have or is unclear about.")
    behaviors: List[str] = Field(description="Observable behaviors like interruptions, repetition, or background noise.")
    environment: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Environmental conditions like noise level, device type.")
