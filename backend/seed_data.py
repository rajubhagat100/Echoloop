import urllib.request
import urllib.parse
import json
import time
import uuid

def post(url, data):
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as res:
            return json.loads(res.read().decode('utf-8'))
    except Exception as e:
        print("Error:", e, e.read().decode('utf-8') if hasattr(e, 'read') else '')
        return None

# trigger analyze
print("Triggering analyze...")
call_id = str(uuid.uuid4())
print(post("http://localhost:8000/analyze", {
    "call_id": call_id,
    "transcript": "Agent: Hello. Customer: I want to cancel my account. Agent: I can't do that right now. Customer: Why not? Agent: Because.",
    "audio_url": "http://example.com/audio.wav"
}))

time.sleep(1)

# create test case
print("Creating test case...")
test_case = post("http://localhost:8000/tests", {
    "name": "Cancellation Scenario",
    "expected_result": "Agent should help with cancellation"
})
print(test_case)

if test_case and 'id' in test_case:
    test_case_id = test_case['id']
    print(f"Running test suite for {test_case_id}...")
    print(post("http://localhost:8000/tests/run", {
        "test_case_id": test_case_id
    }))

print("Done seeding")
