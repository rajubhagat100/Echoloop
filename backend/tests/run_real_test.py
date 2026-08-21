import json

import sys
from pathlib import Path

# Add project root to sys.path for direct CLI execution
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.pipeline import run_pipeline



def main():
    transcript = """
Agent: Thank you for calling EchoStore. How can I help you today?
Customer: [Background traffic noise] Hello? Haan, mera ek issue hai. I want a refund for my last order.
Agent: I can certainly help you with a refund. Could you please provide your order ID?
Customer: Arey yaar, order ID yaad nahi hai. I don't remember it. Can you just check with my phone number?
Agent: For security reasons, I need the exact order ID to process a refund. Do you have the email confirmation?
Customer: [Interrupts] Arre, I'm driving right now! I told you I don't have it. Wait, I think it ends with P 5.
Agent: I heard you say the order ends with V 5. Let me check our records.
Customer: No, no! P as in Papa, 5!
Agent: I'm sorry, I have searched for orders ending in V 5 and could not find any matches in your account. It appears no such order exists.
Customer: Kya bol rahe ho? I placed it yesterday! This is ridiculous, you guys are just trying to steal my money. 
Agent: Sir, please calm down. Without a valid order ID, I cannot process...
Customer: [Interrupts] Bakwaas service hai! I'm never shopping here again. Just cancel my whole account! [Hangs up]
"""

    payload = {
        "call_id": "real_test_001",
        "transcript": transcript.strip(),
        "metadata": {
            "language": "hi-en",
            "background_noise": True,
            "network_quality": "poor",
        },
        "expected_outcome": "Process refund by finding order details",
        "actual_outcome": "Call failed, agent could not find order due to ASR error and lack of fallback search",
    }

    print("Running Real LLM Pipeline (Canonical Failure Test)...")
    result = run_pipeline(payload)

    print("\n--- PIPELINE EXECUTION RESULT ---")
    print(json.dumps(result.model_dump(), indent=2))


if __name__ == "__main__":
    main()
