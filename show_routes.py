import json
import urllib.request

url = "http://127.0.0.1:8000/openapi.json"

try:
    data = json.loads(urllib.request.urlopen(url).read().decode("utf-8"))

    print("\n========== HACKPREV API ROUTES ==========\n")

    for path, methods in data.get("paths", {}).items():
        for method, details in methods.items():
            print(method.upper(), path)
            print("  ", details.get("summary", "API endpoint"))

    print("\n=========================================")

except Exception as error:
    print("Could not read API routes:", error)
