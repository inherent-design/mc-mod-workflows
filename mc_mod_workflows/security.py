"""Keep reviewed host advisories visible while gating unclassified dependency findings."""

import argparse
import json
from pathlib import Path
import re
import sys

BLOCKING = {"HIGH", "CRITICAL"}
SEVERITIES = BLOCKING | {"UNKNOWN", "LOW", "MEDIUM"}


def load_json(path, maximum):
    if path.stat().st_size > maximum:
        raise ValueError("Security input exceeds its size limit")
    return json.loads(path.read_text(encoding="utf-8"))


def provided_packages(policy):
    if not isinstance(policy, dict) or policy.get("schemaVersion") != 1:
        raise ValueError("Unsupported security policy")
    entries = policy.get("providedRuntime")
    if not isinstance(entries, list):
        raise ValueError("Missing provided-runtime policy")
    result = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid provided-runtime entry")
        package, versions, reason = (entry.get(key) for key in ("package", "versions", "reason"))
        if (not isinstance(package, str) or not re.fullmatch(r"[\w.-]+:[\w.-]+", package)
                or not isinstance(versions, list) or not versions
                or not isinstance(reason, str) or not reason.strip()):
            raise ValueError("Provided-runtime policy needs exact packages, versions and reasons")
        for version in versions:
            if not isinstance(version, str) or not re.fullmatch(r"[\w.+-]+", version):
                raise ValueError("Provided-runtime versions must be exact")
            key = (package, version)
            if key in result:
                raise ValueError("Duplicate provided-runtime policy")
            result[key] = reason
    return result


def review(report, policy, expected):
    provided = provided_packages(policy)
    if not isinstance(report, dict) or report.get("SchemaVersion") != 2:
        raise ValueError("Unsupported Trivy report")
    results = report.get("Results")
    if not isinstance(results, list):
        raise ValueError("Missing dependency inventory results")
    expected = set(expected)
    seen, findings = set(), []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Invalid dependency inventory result")
        target = result.get("Target")
        if not isinstance(target, str):
            raise ValueError("Missing dependency inventory target")
        target = target.replace("\\", "/")
        if target not in expected or target in seen:
            raise ValueError("Unknown or duplicate dependency inventory target")
        seen.add(target)
        vulnerabilities = result.get("Vulnerabilities", [])
        if vulnerabilities is None:
            vulnerabilities = []
        if not isinstance(vulnerabilities, list):
            raise ValueError("Invalid vulnerability list")
        for finding in vulnerabilities:
            if not isinstance(finding, dict):
                raise ValueError("Invalid vulnerability")
            fields = [finding.get(key) for key in
                      ("VulnerabilityID", "PkgName", "InstalledVersion", "Severity")]
            if not all(isinstance(value, str) and value for value in fields):
                raise ValueError("Incomplete vulnerability identity")
            identifier, package, version, severity = fields
            if severity not in SEVERITIES:
                raise ValueError("Unknown vulnerability severity")
            reason = provided.get((package, version))
            disposition = ("provided-advisory" if reason else
                           "blocking" if severity in BLOCKING else "below-threshold")
            findings.append({"target": target, "id": identifier, "package": package,
                             "version": version, "severity": severity, "disposition": disposition,
                             "reason": reason or "Not classified as a reviewed provided runtime"})
    if seen != expected:
        raise ValueError("Dependency inventory is incomplete")
    blocked = sum(f["disposition"] == "blocking" for f in findings)
    return {"status": "FAIL" if blocked else "PASS", "blockingFindings": blocked,
            "providedAdvisories": sum(f["disposition"] == "provided-advisory" for f in findings),
            "targets": sorted(seen), "findings": findings}


def summary(result):
    lines = ["## Dependency security review", "", "Status: " + result["status"], ""]
    if result["status"] == "ERROR":
        lines += ["The scan or policy could not be evaluated. Release qualification failed.", ""]
    else:
        lines += [f"Blocking findings: {result['blockingFindings']}. "
                  f"Reviewed host advisories: {result['providedAdvisories']}.", "",
                  "Host advisories remain unresolved; this status is not a whole-game security certification.",
                  "", "| Inventory | Blocking | Host advisories |", "| --- | ---: | ---: |"]
        for target in result["targets"]:
            rows = [f for f in result["findings"] if f["target"] == target]
            lines.append(f"| {target} | {sum(f['disposition'] == 'blocking' for f in rows)} | "
                         f"{sum(f['disposition'] == 'provided-advisory' for f in rows)} |")
        lines.append("")
    return "\n".join(lines)


def secret_findings(report):
    """Trivy omits Results for a completed empty scan; absence is not a malformed row."""
    if (not isinstance(report, dict) or type(report.get('SchemaVersion')) is not int
            or report['SchemaVersion'] != 2 or report.get('ArtifactType') not in {'repository','filesystem'}
            or not isinstance(report.get('ArtifactName'),str) or not report['ArtifactName']
            or not isinstance(report.get('CreatedAt'),str) or not report['CreatedAt']):
        raise ValueError('Secret scan report header is incomplete')
    results=report.get('Results',[])
    if not isinstance(results,list):raise ValueError('Secret scan results must be an array')
    findings=[]
    for row in results:
        if not isinstance(row,dict) or row.get('Class')!='secret' or not isinstance(row.get('Secrets'),list):
            raise ValueError('Secret scan contains an unsupported/incomplete result row')
        for finding in row['Secrets']:
            if not isinstance(finding,dict) or not all(isinstance(finding.get(k),str) and finding[k] for k in ['RuleID','Category','Severity']):
                raise ValueError('Secret scan finding identity is incomplete')
            findings.append(finding)
    return findings


def secret_summary(report):
    findings=secret_findings(report)
    rows=[]
    for result in report.get('Results',[]):
        for finding in result['Secrets']:
            rows.append({'target':result.get('Target'),'ruleId':finding['RuleID'],
                         'category':finding['Category'],'severity':finding['Severity'],
                         'startLine':finding.get('StartLine'),'endLine':finding.get('EndLine')})
    # Never copy Match, Code, raw lines, source metadata, or response bodies into artifacts.
    return {'schemaVersion':1,'kind':'secret-review','secretFindings':len(findings),'findings':rows}
