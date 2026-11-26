
"""Read-only collection of Cisco IOS / IOS-XE operational data."""

import argparse
from getpass import getpass
from pathlib import Path

from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
    ReadTimeout,
)

from .logging_config import configure_logging

BASE_DIR = Path(__file__).resolve().parent.parent

INTERFACES_COMMAND = "show ip interface brief"
CONFIG_COMMAND = "show running-config | section ^interface"

COLLECTION_COMMANDS = [
    INTERFACES_COMMAND,
    CONFIG_COMMAND,
]


def collect_router_data(device, commands, logger):
    outputs = {}

    with ConnectHandler(**device) as connection:

        if not connection.check_enable_mode():
            connection.enable()

        prompt = connection.find_prompt()

        logger.info(
            "SSH connected | host=%s prompt=%s",
            device["host"],
            prompt,
        )

        for command in commands:
            logger.debug(
                "Executing | host=%s command=%s",
                device["host"],
                command,
            )

            outputs[command] = connection.send_command(
                command,
                read_timeout=60,
            )

    logger.info("SSH session closed | host=%s", device["host"])

    return {
        "host": device["host"],
        "prompt": prompt,
        "commands": outputs,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Collect data from one Cisco device"
    )
    parser.add_argument("--host", required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logger = configure_logging(BASE_DIR, verbose=args.verbose)

    password = getpass("SSH password: ")
    enable_password = getpass("Enable password: ")

    device = {
        "device_type": "cisco_ios",
        "host": args.host,
        "username": args.username,
        "password": password,
        "secret": enable_password,
        "conn_timeout": 10,
    }

    try:
        result = collect_router_data(
            device, COLLECTION_COMMANDS, logger
        )
    except (
        NetmikoAuthenticationException,
        NetmikoTimeoutException,
        ReadTimeout,
    ) as error:
        logger.error(
            "Collection failed | host=%s error=%s",
            args.host,
            error,
        )
        raise SystemExit(1) from error

    print(f"Router: {result['prompt']}")

    for command, output in result["commands"].items():
        print(
            f"{command}: {len(output)} characters collected"
        )


if __name__ == "__main__":
    main()
