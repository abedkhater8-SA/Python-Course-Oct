from nornir import InitNornir

nr = InitNornir(
    config_file="nornir_lab/config.yaml"
)

print(f"Total devices: {len(nr.inventory.hosts)}")

for name, host in nr.inventory.hosts.items():
    print(f"Device: {name}")
    print(f"IP: {host.hostname}")
    print(f"Platform: {host.platform}")
    print(f"Site: {host['site']}")
    print(f"Role: {host['role']}")
    print(f"port: {host.port}")

