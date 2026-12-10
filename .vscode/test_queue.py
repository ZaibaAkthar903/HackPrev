
import urllib.request
import urllib.error
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

API_URL = "http://127.0.0.1:8000/api/demo?cost=1"
STATS_URL = "http://127.0.0.1:8000/api/security/stats"


def send_request(number):
    try:
        response = urllib.request.urlopen(API_URL, timeout=15)
        return "Request {}: ACCEPTED".format(number)

    except urllib.error.HTTPError as error:
        return "Request {}: BLOCKED ({})".format(number, error.code)

    except Exception as error:
        return "Request {}: ERROR ({})".format(number, error)


def get_stats():
    try:
        response = urllib.request.urlopen(STATS_URL, timeout=3)
        return json.loads(response.read().decode())
    except Exception as error:
        print("Stats error:", error)
        return {}


print("HACKPREV LIVE QUEUE TEST")
print("Sending 15 simultaneous requests...")
print("--------------------------------")

with ThreadPoolExecutor(max_workers=15) as executor:

    futures = [
        executor.submit(send_request, i)
        for i in range(1, 16)
    ]

    while not all(future.done() for future in futures):

        stats = get_stats()

        print(
            "ACTIVE:", stats.get("active_requests"),
            "| QUEUED:", stats.get("queue_size"),
            "| REJECTED:", stats.get("rejected_requests")
        )

        time.sleep(0.2)

    print("--------------------------------")

    for future in as_completed(futures):
        print(future.result())

print("--------------------------------")
print("LIVE QUEUE TEST COMPLETED")
