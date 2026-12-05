from getpass import getpass
from nornir import InitNornir
from nornir.core.inventory import ConnectionOptions
from nornir_netmiko.tasks import netmiko_send_command
from nornir_utils.plugins.functions import print_result
from nornir.core.task import Task, Result
from nornir_netmiko.tasks import netmiko_send_command


nr = InitNornir(config_file="nornir_lab/config.yaml")

# SSH Creds:

nr.inventory.defaults.username = input("SSH username: ")
nr.inventory.defaults.password = getpass("SSH Password:")
nr.inventory.defaults.connection_options["netmiko"] = ConnectionOptions(
    extras={"secret": getpass("Enable password: ")})

hq_routers = nr.filter(site="HQ")
print(hq_routers.inventory.hosts.keys())

def collect_router_info(task: Task) -> Result:

    task.run(
        task=netmiko_send_command,
        command_string="show ip interface brief",
        enable=True
    )

    task.run(
        task=netmiko_send_command,
        command_string="show version",
        enable=True
    )

    task.run(
        task=netmiko_send_command,
        command_string="show ip route",
        enable=True
    )


    return Result(
        host=task.host,
        result="Collection completed"
    )

results = hq_routers.run(task=collect_router_info)


#print result status for each host
for hostname, multi_result in results.items():

    if multi_result.failed:
        print(f"{hostname}: FAILED")
    else:
        print(f"{hostname}: SUCCESS")
        
total= len(results)
failed= len(results.failed_hosts)
successful = total - failed
print(f"Total number of devices: {total}")
print(f"Failed devices: {failed}")
print(f"Successful devices: {successful}")

nr.close_connections()

