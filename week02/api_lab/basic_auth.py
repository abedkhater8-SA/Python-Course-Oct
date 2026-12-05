import requests

url = "https://httpbin.org/basic-auth/labuser/labpass"

response = requests.get(
    url,
    auth=("labuser", "labpasssss"),
    timeout=10
)

response.raise_for_status()

print(response.status_code)
print(response.json())