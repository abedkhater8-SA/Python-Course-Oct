import requests

url = "https://stat.ripe.net/data/network-info/data.json"

def get_network_info(ip_address):

    params = {
        "resource": ip_address

    }

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    network_info = data["data"]
    bgp_info = {
        "asns": network_info["asns"],
        "prefixes": network_info["prefix"],
        "ip_address": params["resource"]
    }
    return bgp_info


def main():
    ip_addresses = [
        "8.8.8.8",
        "1.1.1.1",
        "9.9.9.9"
    ]

    for ip in ip_addresses:
        try:
            bgp_info = get_network_info(ip)
            print(f"IP_address: {bgp_info['ip_address']}")
            print(f"ASNs: {bgp_info['asns']}")
            print(f"BGP_prefix: {bgp_info['prefixes']}")
            print("-" * 40)
        except requests.exceptions.RequestException as e:
            print(f"Error retrieving network info for {ip}: {e}")

if __name__ == "__main__":
    main()