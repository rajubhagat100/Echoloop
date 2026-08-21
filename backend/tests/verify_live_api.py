import json
import urllib.request


def post(url: str, data: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get(url: str) -> dict:
    with urllib.request.urlopen(url) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_verification():
    print("\n--- Verifying Live EchoLoop API Endpoints & Graceful Degradation ---")

    # 1. Health & Dependency Health Check
    health = get("http://127.0.0.1:8000/health")
    print(f"[OK] GET /health -> {health}")
    assert health["status"] == "ok"

    dep_health = get("http://127.0.0.1:8000/health/dependencies")
    print(f"[OK] GET /health/dependencies -> {dep_health}")
    assert dep_health["database"] == "ok"
    assert dep_health["redis"] == "ok"

    # 2. Calls
    call = post(
        "http://127.0.0.1:8000/calls",
        {
            "transcript": "Agent: EchoLoop Support. User: Flight canceled due to bad weather.",
            "audio_url": "https://echoloop.storage/calls/call_101.wav",
            "events": [{"timestamp": 1.2, "event": "user_speech"}],
            "metadata": {"customer_id": "cust_101", "priority": "high"},
        },
    )
    call_id = call["id"]
    print(f"[OK] POST /calls -> Created ID: {call_id}")

    fetched_call = get(f"http://127.0.0.1:8000/calls/{call_id}")
    print(f"[OK] GET /calls/{call_id} -> Transcript: '{fetched_call['transcript'][:30]}...'")
    assert fetched_call["id"] == call_id

    # 3. Analyze
    analysis = post("http://127.0.0.1:8000/analyze", {"call_id": call_id})
    failure_id = analysis["failure_id"]
    print(f"[OK] POST /analyze -> Status: {analysis['status']}, Failure ID: {failure_id}")
    assert analysis["status"] == "enqueued"

    # 4. Failures & Status
    failures = get("http://127.0.0.1:8000/failures")
    print(f"[OK] GET /failures -> Total count: {len(failures)}")
    assert len(failures) >= 1

    failure = get(f"http://127.0.0.1:8000/failures/{failure_id}")
    print(f"[OK] GET /failures/{failure_id} -> Type: {failure['failure_type']}, Status: {failure.get('status')}")
    assert failure["id"] == failure_id
    assert "status" in failure

    # 5. Tests
    test_case = post(
        "http://127.0.0.1:8000/tests",
        {
            "name": "Flight Cancellation Voice Twin Test",
            "scenario_id": failure["digital_twins"][0]["id"] if failure["digital_twins"] else None,
            "expected_result": {"pass_threshold": 0.85, "max_latency_ms": 2000},
        },
    )
    test_id = test_case["id"]
    print(f"[OK] POST /tests -> Created Test ID: {test_id}, Name: {test_case['name']}")

    tests_list = get("http://127.0.0.1:8000/tests")
    print(f"[OK] GET /tests -> Total test cases: {len(tests_list)}")
    assert len(tests_list) >= 1

    # 6. Run Test
    test_run = post("http://127.0.0.1:8000/tests/run", {"test_case_id": test_id})
    print(f"[OK] POST /tests/run -> Status: {test_run['status']}, Run ID: {test_run['test_run_id']}")
    assert test_run["status"] == "enqueued"

    print("\n--- ALL VERIFICATIONS PASSED SUCCESSFULLY ---\n")


if __name__ == "__main__":
    run_verification()
