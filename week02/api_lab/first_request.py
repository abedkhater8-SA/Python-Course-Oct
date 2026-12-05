import requests

url = "https://stat.ripe.net/data/network-info/data.json"

params = {
    "resource": "8.8.8.8"
}

response = requests.get(
    url,
    params=params,
    timeout=10
)

print(response.status_code)
print(response.json())
print(type(response))
print(type(response.json()))

