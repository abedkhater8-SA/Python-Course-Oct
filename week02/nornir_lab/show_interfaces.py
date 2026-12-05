from getpass import getpass

from nornir import InitNornir
from nornir.core.inventory import ConnectionOptions
from nornir_netmiko.tasks import netmiko_send_command
from nornir_utils.plugins.functions import print_result


nr = InitNornir(config_file="nornir_lab/config.yaml")

# SSH credentials
nr.inventory.defaults.username = input("SSH username: ")
nr.inventory.defaults.password = getpass("SSH password: ")

# Cisco enable password
nr.inventory.defaults.connection_options["netmiko"] = ConnectionOptions(
    extras={"secret": getpass("Enable password: ")}
)

# Select one router for our first test


# Execute a Cisco command
results = nr.run(
    task=netmiko_send_command,
    command_string="show ip interface brief",
    enable=True
)

# Display results
print_result(results)

nr.close_connections()