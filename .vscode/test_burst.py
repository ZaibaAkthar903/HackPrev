
import asyncio
import aiohttp

URL = "http://127.0.0.1:8000/api/demo?cost=1&priority=normal"

async def send_request(session, number):
    try:
        async with session.get(URL) as response:
            data = await response.json()
            return response.status, data
    except Exception as error:
        return 0, str(error)

async def main():
    print("HACKPREV BURST ATTACK TEST")
    print("Sending 40 simultaneous requests...")
    print("-" * 40)

    async with aiohttp.ClientSession() as session:
        tasks = [
            send_request(session, i)
            for i in range(40)
        ]

        results = await asyncio.gather(*tasks)

    accepted = sum(
        1 for status, data in results
        if data.get("status") == "SUCCESS"
    )

    blocked = sum(
        1 for status, data in results
        if data.get("status") == "BLOCKED"
    )

    print("Total requests:", len(results))
    print("Accepted:", accepted)
    print("Blocked:", blocked)

    for status, data in results:
        if data.get("status") == "BLOCKED":
            print("BLOCKED:", data.get("message"))

asyncio.run(main())
