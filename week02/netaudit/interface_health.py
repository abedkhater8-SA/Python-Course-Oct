import json
from pathlib import Path

from .interface_parser import parse_router_interfaces


BASE_DIR = Path(__file__).resolve().parent.parent


def validate_interface(actual, expected):
    if (
        actual["status"] == expected["status"]
        and actual["proto"] == expected["proto"]
    ):
        return "HEALTHY"

    if expected["status"] == "up" and expected["proto"] == "up":
        return "CRITICAL"

    return "WARNING"

def build_validation_result(
    router, interface, expected, health, interface_name=None
):
    return {
        "hostname": router["hostname"],
        "interface": interface["interface"] if interface is not None else interface_name,
        "actual_status": interface["status"] if interface is not None else None,
        "actual_proto": interface["proto"] if interface is not None else None,
        "expected_status": expected["status"] if expected is not None else None,
        "expected_proto": expected["proto"] if expected is not None else None,
        "health": health
    }

def validate_router_interfaces(parsed_routers, expectations):
    findings = []

    for router in parsed_routers:

        if router["parse_status"] != "PARSED":
            findings.append(build_validation_result(router, None, None, "NO_DATA"))
            continue
        expected_interfaces = expectations.get(router["hostname"],{})

        actual_name = [interface["interface"] for interface in router["interfaces"]]
        for interface in expected_interfaces.keys():
            if interface not in actual_name:
                findings.append(build_validation_result(router, None, expected_interfaces[interface], "MISSING_INTERFACE", interface_name= interface ))
        for actual_interface in router["interfaces"]:
            interface_name = actual_interface["interface"]
            expected_interface = expected_interfaces.get(interface_name)
            if expected_interface is None:
                findings.append(build_validation_result(router, actual_interface, None, "NO_EXPECTATION"))
                continue

            health = validate_interface(actual_interface, expected_interface)
            findings.append(build_validation_result(router, actual_interface, expected_interface, health))

        

        ...

    return findings


def main():

    report_file = BASE_DIR / "output" / "router_data.json"

    with report_file.open("r", encoding="utf-8") as devices_file:
        router_data = json.load(devices_file)

    expectations_file = BASE_DIR / "config" / "interface_expectations.json"
    with expectations_file.open("r", encoding="utf-8") as expected_file:
        expectations = json.load(expected_file)

    parsed_routers = parse_router_interfaces(router_data)
    findings = validate_router_interfaces(parsed_routers, expectations)

    print(json.dumps(findings, indent=4))

    ...


if __name__ == "__main__":
    main()