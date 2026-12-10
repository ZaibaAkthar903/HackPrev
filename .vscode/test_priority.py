
import urllib.request
import urllib.error
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "http://127.0.0.1:8000/api/demo"

def send_request(number, priority):
    url = BASE_URL + "?cost=1&priority=" + priority

    try:
        response = urllib.request.urlopen(url, timeout=15)
        data = json.loads(response.read().decode())

        return "{} {}: {}".format(
            priority.upper(), number, data["status"]
        )

    except urllib.error.HTTPError as error:
        data = json.loads(error.read().decode())

        return "{} {}: BLOCKED ({})".format(
            priority.upper(), number, data["message"]
        )

    except Exception as error:
        return "{} {}: ERROR {}".format(
            priority.upper(), number, error
        )


print("HACKPREV PRIORITY PROTECTION TEST")
print("----------------------------------")
print("Sending 10 NORMAL and 2 CRITICAL requests")

with ThreadPoolExecutor(max_workers=12) as executor:

    futures = []

    for i in range(1, 11):
        futures.append(
            executor.submit(send_request, i, "normal")
        )

    for i in range(1, 3):
        futures.append(
            executor.submit(send_request, i, "critical")
        )

    for future in as_completed(futures):
        print(future.result())

print("----------------------------------")
print("PRIORITY TEST COMPLETED")
