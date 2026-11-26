
"""Sequential multi-router Cisco SSH collector."""

import argparse
import json
import os

from getpass import getpass
from pathlib import Path
from time import sleep

from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
    ReadTimeout,
)

from .inventory import load_json_file
from .logging_config import configure_logging
from .ssh_client import (
    COLLECTION_COMMANDS,
    collect_router_data,
)

BASE_DIR = Path(__file__).resolve().parent.parent


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Multi-router Cisco collector"
    )
    parser.add_argument("--username", required=True)
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args()


def build_connection(router, username, password, enable_password):
    return {
        "device_type": router.get("device_type", "cisco_ios"),
        "host": router["host"],
        "username": username,
        "password": password,
        "secret": enable_password,
        "conn_timeout": 10,
    }


def build_result(
    router, status, attempt,
    data=None, error_type=None, error=None
):
    result = {
        "hostname": router["hostname"],
        "site": router.get("site", "UNKNOWN"),
        "host": router["host"],
        "status": status,
        "attempt": attempt,
    }

    if data is not None:
        result["data"] = data

    if error_type is not None:
        result["error_type"] = error_type

    if error is not None:
        result["error"] = error

    return result


def collect_one_router(
    router,
    username,
    password,
    enable_password,
    commands,
    logger,
    max_attempts=3,
    retry_delay=2,
):
    device = build_connection(
        router, username, password, enable_password
    )

    for attempt in range(1, max_attempts + 1):
        logger.info(
            "Collection attempt | host=%s attempt=%d/%d",
            router["host"],
            attempt,
            max_attempts,
        )

        try:
            output = collect_router_data(
                device, commands, logger
            )

        except NetmikoAuthenticationException as error:
            logger.error(
                "Authentication failed | host=%s",
                router["host"],
            )
            return build_result(
                router, "failed", attempt,
                error_type="AUTH_FAILED",
                error=str(error),
            )

        except ReadTimeout as error:
            if attempt < max_attempts:
                logger.warning(
                    "Read timeout; retrying | host=%s next_attempt=%d",
                    router["host"],
                    attempt + 1,
                )
                sleep(retry_delay)
                continue

            return build_result(
                router, "failed", attempt,
                error_type="READ_TIMEOUT",
                error=str(error),
            )

        except NetmikoTimeoutException as error:
            retryable = (
                "TCP connection to device failed" in str(error)
            )

            if retryable and attempt < max_attempts:
                logger.warning(
                    "TCP connection failed; retrying | "
                    "host=%s next_attempt=%d",
                    router["host"],
                    attempt + 1,
                )
                sleep(retry_delay)
                continue

            return build_result(
                router, "failed", attempt,
                error_type="CONNECTION_FAILED",
                error=str(error),
            )

        except Exception as error:
            logger.exception(
                "Unexpected collector failure | host=%s",
                router["host"],
            )
            return build_result(
                router, "failed", attempt,
                error_type="UNEXPECTED_ERROR",
                error=str(error),
            )

        else:
            return build_result(
                router, "success", attempt, data=output
            )

    raise RuntimeError("Unexpected retry-loop exit")


def collect_all_routers(
    routers, username, password, enable_password,
    commands, logger
):
    results = []

    for router in routers:
        result = collect_one_router(
            router,
            username,
            password,
            enable_password,
            commands,
            logger,
        )
        results.append(result)

    return results


def save_private_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    fd = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600,
    )

    try:
        os.fchmod(fd, 0o600)

        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        raise


def main():
    args = parse_arguments()
    logger = configure_logging(
        BASE_DIR, verbose=args.verbose
    )

    routers = load_json_file(
        BASE_DIR / "config" / "ssh_devices.json"
    )

    password = getpass("SSH password: ")
    enable_password = getpass("Enable password: ")

    results = collect_all_routers(
        routers,
        args.username,
        password,
        enable_password,
        COLLECTION_COMMANDS,
        logger,
    )

    output_file = BASE_DIR / "output" / "router_data.json"
    save_private_json(output_file, results)

    successful = sum(
        r["status"] == "success" for r in results
    )

    retries = sum(
        r["attempt"] - 1 for r in results
    )

    print(
        f"Routers: {len(results)} | "
        f"Success: {successful} | "
        f"Failed: {len(results) - successful} | "
        f"Retries: {retries}"
    )
    print(f"Raw report: {output_file}")


if __name__ == "__main__":
    main()
