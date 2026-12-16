"""Private, unsuppressed package and advisory inventory from native JSON."""

import argparse
import json
import re
from pathlib import Path


def require(condition):
    if not condition:
        raise ValueError("incomplete evidence")


def unique(items):
    result = dict(items)
    require(len(items) == len(result))
    return result


def parse(raw):
    return json.loads(
        raw, object_pairs_hook=unique, parse_constant=lambda _: require(False)
    )


def rows(value):
    require(isinstance(value, list))
    return value


def string(value):
    require(isinstance(value, str) and value.strip())
    return value


def package_key(purl, tool):
    # Trivy omits Syft's optional Debian source package qualifier.
    if not purl:
        return tool
    base, _, query = string(purl).partition("?")
    fields = sorted(
        item
        for item in query.split("&")
        if item and not (base.startswith("pkg:deb/") and item.startswith("upstream="))
    )
    return base + ("?" + "&".join(fields) if fields else "")


def normalize(syft, trivy, grype):
    packages = []
    groups = {}
    for p in rows(syft["artifacts"]):
        packages.append(
            {
                "name": string(p["name"]),
                "version": string(p["version"]),
                "type": string(p["type"]),
                "purl": p.get("purl"),
                "licenses": [
                    x.get("spdxExpression") or x.get("value")
                    for x in rows(p.get("licenses") or [])
                ],
                "locations": [x["path"] for x in rows(p.get("locations", []))],
            }
        )
    require(packages and rows(trivy["Results"]))
    secret = False

    def record(tool, advisory, aliases, name, version, purl, severity, **metadata):
        ids = sorted({string(x).upper() for x in [advisory, *aliases]})
        cves = [x for x in ids if re.fullmatch(r"CVE-\d{4}-\d{4,}", x)]
        canonical = cves[0] if len(cves) == 1 else advisory.upper()
        # Avoid merging identically named packages across ecosystems.
        key = (canonical, string(name), string(version), package_key(purl, tool))
        group = groups.setdefault(
            key,
            {
                "id": canonical,
                "name": name,
                "version": version,
                "purl": purl,
                "observations": [],
            },
        )
        group["observations"].append(
            dict(
                tool=tool,
                original_purl=purl,
                aliases=ids,
                severity=string(severity).upper(),
                **metadata,
            )
        )

    for target in trivy["Results"]:
        secret |= bool(rows(target.get("Secrets", [])))
        for f in rows(target.get("Vulnerabilities", [])):
            record(
                "trivy",
                f["VulnerabilityID"],
                [],
                f["PkgName"],
                f["InstalledVersion"],
                (f.get("PkgIdentifier") or {}).get("PURL"),
                f["Severity"],
                source=f.get("SeveritySource"),
                fixed=f.get("FixedVersion"),
                status=f.get("Status"),
                url=f.get("PrimaryURL"),
                location=target["Target"],
                ecosystem=target.get("Type"),
            )
    for match in rows(grype["matches"]):
        f = match["vulnerability"]
        p = match["artifact"]
        record(
            "grype",
            f["id"],
            [x["id"] for x in rows(match.get("relatedVulnerabilities") or [])],
            p["name"],
            p["version"],
            p.get("purl"),
            f["severity"],
            source=f.get("namespace"),
            fixed=f.get("fix"),
            url=f.get("dataSource"),
            location=p.get("locations"),
            ecosystem=p.get("type"),
            kev=bool(f.get("knownExploited")),
            epss=f.get("epss"),
        )
    for group in groups.values():
        observations = group["observations"]
        group["single_scanner"] = len({x["tool"] for x in observations}) == 1
        group["severity_disagreement"] = len({x["severity"] for x in observations}) > 1
    return {
        "schema": 1,
        "packages": packages,
        "findings": list(groups.values()),
        "secret_detected": secret,
        "ignored": bool(grype.get("ignoredMatches")),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    try:
        print(
            json.dumps(
                normalize(
                    *(
                        parse((root / name).read_bytes())
                        for name in ("sbom.syft.json", "trivy.json", "grype.json")
                    )
                ),
                allow_nan=False,
            )
        )
    except (OSError, KeyError, TypeError, AttributeError, ValueError, RecursionError):
        parser.error("missing or malformed scan data")
