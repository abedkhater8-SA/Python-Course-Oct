
"""Audit every discovered interface against compliance baselines."""

import json
from pathlib import Path

from ntc_templates.parse import ParsingException, parse_output

from .ssh_client import CONFIG_COMMAND, INTERFACES_COMMAND
from .multi_collector import save_private_json

BASE_DIR = Path(__file__).resolve().parent.parent

CLI_ERRORS = (
    "% Invalid input",
    "% Incomplete command",
    "% Ambiguous command",
    "% Authorization failed",
    "% Error",
)


def invalid_output(output):
    return (
        not isinstance(output, str)
        or not output.strip()
        or any(error in output for error in CLI_ERRORS)
    )


def split_interface_configs(raw_output):
    sections = {}
    current_name = None
    current_lines = []

    for line in raw_output.splitlines():

        if line.startswith("interface "):
            if current_name is not None:
                sections[current_name] = "\n".join(current_lines)

            current_name = line.split(maxsplit=1)[1]
            current_lines = [line]

        elif current_name is not None and line.startswith((" ", "\t")):
            current_lines.append(line)

    if current_name is not None:
        sections[current_name] = "\n".join(current_lines)

    return sections


def check_config(actual_config, required, forbidden):
    actual_lines = {
        line.strip()
        for line in actual_config.splitlines()
        if line.strip()
    }

    return {
        "missing_required": [
            cmd for cmd in required
            if cmd not in actual_lines
        ],
        "forbidden_present": [
            cmd for cmd in forbidden
            if cmd in actual_lines
        ],
    }


def build_finding(
    hostname, interface, status,
    missing=None, forbidden=None, detail=None
):
    finding = {
        "hostname": hostname,
        "interface": interface,
        "missing_required": missing if missing is not None else [],
        "forbidden_present": forbidden if forbidden is not None else [],
        "compliance_status": status,
    }

    if detail:
        finding["detail"] = detail

    return finding


def build_config_records(collection_results, expectations):
    records = []
    coverage_findings = []
    collected_hostnames = set()

    for router in collection_results:
        hostname = router["hostname"]
        collected_hostnames.add(hostname)

        if router["status"] != "success":
            coverage_findings.append(
                build_finding(
                    hostname,
                    None,
                    "NO_DATA",
                    detail=router.get("error_type", "SSH_FAILED"),
                )
            )
            continue

        commands = router["data"]["commands"]

        interface_text = commands.get(INTERFACES_COMMAND)
        config_text = commands.get(CONFIG_COMMAND)

        if invalid_output(interface_text) or invalid_output(config_text):
            coverage_findings.append(
                build_finding(
                    hostname,
                    None,
                    "NO_DATA",
                    detail="Missing, empty, or rejected CLI output",
                )
            )
            continue

        try:
            parsed_interfaces = parse_output(
                platform="cisco_ios",
                command=INTERFACES_COMMAND,
                data=interface_text,
            )

        except ParsingException as error:
            coverage_findings.append(
                build_finding(
                    hostname,
                    None,
                    "NO_DATA",
                    detail=f"Interface parsing failed: {error}",
                )
            )
            continue

        if not parsed_interfaces:
            coverage_findings.append(
                build_finding(
                    hostname,
                    None,
                    "NO_DATA",
                    detail="No interfaces parsed from show ip interface brief",
                )
            )
            continue

        sections = split_interface_configs(config_text)

        # Combine operational interface discovery
        # with explicitly configured interfaces.
        discovered = (
            {item["interface"] for item in parsed_interfaces}
            | set(sections)
        )

        for interface_name in sorted(discovered):
            records.append({
                "hostname": hostname,
                "interface": interface_name,
                "config": sections.get(interface_name, ""),
                "source": (
                    "CONFIG_SECTION"
                    if interface_name in sections
                    else "NO_EXPLICIT_SECTION"
                ),
            })

        expected_names = set(expectations.get(hostname, {}))

        for interface_name in sorted(expected_names - discovered):
            coverage_findings.append(
                build_finding(
                    hostname,
                    interface_name,
                    "MISSING_INTERFACE",
                )
            )

    # Detect expected routers missing from collection results.
    for hostname in sorted(set(expectations) - collected_hostnames):
        coverage_findings.append(
            build_finding(
                hostname,
                None,
                "NOT_IN_INVENTORY",
            )
        )

    return records, coverage_findings


def audit_interface_configs(records, expectations):
    findings = []

    for record in records:
        hostname = record["hostname"]
        interface_name = record["interface"]

        baseline = expectations.get(
            hostname, {}
        ).get(interface_name)

        if baseline is None:
            findings.append(
                build_finding(
                    hostname,
                    interface_name,
                    "NO_BASELINE",
                )
            )
            continue

        check = check_config(
            record["config"],
            baseline.get("required", []),
            baseline.get("forbidden", []),
        )

        if check["missing_required"] or check["forbidden_present"]:
            status = "DRIFT"
        else:
            status = "COMPLIANT"

        findings.append(
            build_finding(
                hostname,
                interface_name,
                status,
                missing=check["missing_required"],
                forbidden=check["forbidden_present"],
                detail=(
                    "No explicit interface section"
                    if record["source"] == "NO_EXPLICIT_SECTION"
                    else None
                ),
            )
        )

    return findings


def main():
    raw_file = BASE_DIR / "output" / "router_data.json"

    baseline_file = (
        BASE_DIR / "config" / "compliance_expectations.json"
    )

    with raw_file.open("r", encoding="utf-8") as file:
        collected = json.load(file)

    with baseline_file.open("r", encoding="utf-8") as file:
        expectations = json.load(file)

    records, coverage_findings = build_config_records(
        collected, expectations
    )

    findings = (
        audit_interface_configs(records, expectations)
        + coverage_findings
    )

    report_file = (
        BASE_DIR / "output" / "compliance_report.json"
    )

    save_private_json(report_file, findings)

    print("\n=== INTERFACE COMPLIANCE SUMMARY ===")

    for status in (
        "COMPLIANT",
        "DRIFT",
        "NO_BASELINE",
        "MISSING_INTERFACE",
        "NO_DATA",
        "NOT_IN_INVENTORY",
    ):
        count = sum(
            f["compliance_status"] == status
            for f in findings
        )
        print(f"{status:20} {count}")

    print("\n=== FINDINGS ===")

    for finding in findings:
        hostname = finding["hostname"]
        interface_name = finding["interface"] or "-"
        status = finding["compliance_status"]

        print(
            f"{hostname:12} "
            f"{interface_name:22} "
            f"{status}"
        )

    print(f"\nReport saved: {report_file}")


if __name__ == "__main__":
    main()
