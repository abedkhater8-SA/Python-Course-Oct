import requests

BASE_URL = "https://httpbin.org"

with requests.Session() as session:

    response = session.get(
        f"{BASE_URL}/cookies/set",
        params={"session_id": "lab123"},
        timeout=10
    )

    response.raise_for_status()

    response = session.get(
        f"{BASE_URL}/cookies",
        timeout=10
    )

    response.raise_for_status()

    print(response.json())