import urllib.request
import urllib.parse
import json

def post(url, data=None, method="POST"):
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8') if data else b'', headers={'Content-Type': 'application/json'} if data else {}, method=method)
    try:
        with urllib.request.urlopen(req) as res:
            return json.loads(res.read().decode('utf-8'))
    except Exception as e:
        print("Error:", e, e.read().decode('utf-8') if hasattr(e, 'read') else '')
        return None

# get failures
print("Getting failures...")
failures = post("http://localhost:8000/failures", method="GET")
if failures and len(failures) > 0:
    f_id = failures[0]["id"]
    print("Updating human review status...", f_id)
    print(post(f"http://localhost:8000/failures/{f_id}/status", {"status": "Accepted"}, method="PATCH"))
    
    print("Triggering replay...", f_id)
    print(post(f"http://localhost:8000/failures/{f_id}/replay", method="POST"))

# get tests
print("Getting tests...")
tests = post("http://localhost:8000/tests", method="GET")
if tests and len(tests) > 0:
    tc_id = tests[0]["id"]
    print("Triggering test run...", tc_id)
    print(post("http://localhost:8000/tests/run", {"test_case_id": tc_id}, method="POST"))
