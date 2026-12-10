import urllib.request
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "http://127.0.0.1:8000/"
TOTAL_REQUESTS = 35

def send_request(number):
    try:
        start = time.time()

        response = urllib.request.urlopen(URL, timeout=60)
        status = response.status
        response.close()

        duration = time.time() - start

        print(
            "REQUEST {:02d} | HTTP {} | {:.2f}s".format(
                number, status, duration
            )
        )

        return status

    except Exception as error:
        print("REQUEST {:02d} | ERROR: {}".format(number, error))
        return 0

print("=" * 55)
print("       HACKPREV - LIVE DEMONSTRATION")
print("=" * 55)
print("Sending 35 simultaneous requests...")
print("-" * 55)

results = []

with ThreadPoolExecutor(max_workers=35) as executor:
    futures = [
        executor.submit(send_request, i)
        for i in range(1, TOTAL_REQUESTS + 1)
    ]

    for future in as_completed(futures):
        results.append(future.result())

print("-" * 55)
print("DEMONSTRATION COMPLETED")
print("Successful:", sum(200 <= r < 300 for r in results))
print("Failed:", sum(r == 0 or r >= 300 for r in results))
print("=" * 55)
