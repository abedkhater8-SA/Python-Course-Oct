from nornir import InitNornir
from nornir.core.task import Task, Result

nr = InitNornir(config_file="nornir_lab/config.yaml")


def device_info(task: Task) -> Result:

    hostname = task.host.name
    ip = task.host.hostname
    site = task.host["site"]
    role = task.host["role"]
    platform = task.host.platform 


    return Result(
        host=task.host,
        result=f"{hostname} | {ip} | {site} | {role} | {platform} "
    )


results = nr.run(task=device_info)

for hostname, multi_result in results.items():
    print(multi_result[0].result)


