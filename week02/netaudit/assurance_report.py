import json
from pathlib import Path
import csv

BASE_DIR = Path(__file__).resolve().parent.parent


def load_findings():
    report_file = BASE_DIR / "output" / "compliance_report.json"

    with report_file.open("r", encoding="utf-8") as file:
        findings = json.load(file)

    return findings


def summarize_findings(findings):
    summary = {}

    for finding in findings:
        status = finding["compliance_status"]
        summary[status] = summary.get(status, 0) + 1

    return summary

def display_drift(findings):
    print("\n=== CONFIGURATION DRIFT ===")

    for finding in findings:
        if finding["compliance_status"] == "DRIFT":
            print(f"\nDevice: {finding['hostname']}")
            print(f"Interface: {finding['interface']}")
            print(f"Missing commands: {finding['missing_required']}")
            print(f"Forbidden commands present: {finding['forbidden_present']}")


def export_csv(findings):
    csv_file = BASE_DIR / "output" / "assurance_report.csv"
    with open(csv_file, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames= ["hostname", "interface", "compliance_status", "missing_required", "forbidden_present"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(findings)


def main():
    findings = load_findings()

    summary = summarize_findings(findings)

    print("\n=== NETWORK ASSURANCE REPORT ===")
    print(f"Total findings: {len(findings)}")

    for status, count in summary.items():
        print(f"{status}: {count}")

    display_drift(findings)
    export_csv(findings)
    



if __name__ == "__main__":
    main()