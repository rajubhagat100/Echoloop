from pydantic import BaseModel, Field
from typing import List, Dict, Any

class DigitalTwin(BaseModel):
    persona: str = Field(description="The customer's persona or character.")
    goal: str = Field(description="The ultimate goal the customer was trying to achieve.")
    intent: str = Field(description="The specific intent or action requested.")
    emotion: str = Field(description="The emotional state of the customer during the call.")
    language: str = Field(description="Language(s) spoken by the customer.")
    speaking_style: str = Field(description="Customer's speaking style (e.g., fast, interruptive).")
    known_information: List[str] = Field(description="Information the customer provided or knew.")
    unknown_information: List[str] = Field(description="Information the customer did not know or could not provide.")
    behaviors: List[str] = Field(description="Specific behaviors exhibited by the customer.")
    environment: Dict[str, Any] = Field(description="Environmental conditions (e.g., background noise).")
