"""Reproduce the three Phase 10 signature experiments from the public research kit."""
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / ".data"
FIXTURES = ROOT / "reports" / "signatures-v1"
MODES = ("shrincs", "p521", "hybrid")


def pinned_json(name, digest):
    raw = (FIXTURES / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"The published fingerprint for {name} does not match this copy")
    return json.loads(raw)


def compare(run, baseline):
    for field in ("format", "shrincsRevision", "signatureCsvSha256", "wycheproofRevision",
                  "wycheproof", "warmupsPerPath", "measuredPerPath"):
        if run[field] != baseline[field]:
            raise ValueError(f"Replay differs from the workstation study for {field}")
    for row, expected in zip(run["vectors"], baseline["vectors"], strict=True):
        for field in ("vector", "signatureBytes", "negativeChecks"):
            if row[field] != expected[field]:
                raise ValueError(f"{expected['vector']} differs for {field}")
        for mode in MODES:
            samples = row["verificationNs"][mode]
            if len(samples) != run["measuredPerPath"] or not all(isinstance(t, int) and t > 0 for t in samples):
                raise ValueError(f"Invalid {mode} measurements for {row['vector']}")
            if statistics.median(samples) / 1e6 != row["medianMs"][mode]:
                raise ValueError(f"{mode} median differs from raw timings for {row['vector']}")


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or later. The published study used Python 3.12.")
    baseline = pinned_json("workstation.json", "b1a9556619f11ace22ce8b9b63e34e99c5138b7a11594579ca073ce33da5f42f")
    pinned_json("p521.json", "3ee157b05c8afadf8bc54d2a1444c5d75a208ddf84a342a27120225102094864")
    env = DATA / "phase10-venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        print("Preparing the local Python environment...", flush=True)
        venv.EnvBuilder(with_pip=True).create(env)
    subprocess.run([python, "-I", "-m", "pip", "--disable-pip-version-check", "install",
                    "--only-binary=:all:", "-r", ROOT / "requirements-phase10.txt"], check=True)

    print("Replaying SHRINCS, ECDSA P-521 and hybrid verification...", flush=True)
    destination = DATA / "phase10-results.json"
    with tempfile.TemporaryDirectory(dir=DATA) as scratch:
        output = Path(scratch) / "results.json"
        subprocess.run([python, "-I", ROOT / "scripts/signature-study.py", "--output", output], check=True)
        run = json.loads(output.read_bytes())
        compare(run, baseline)
        os.replace(output, destination)

    cases = run["wycheproof"]
    controls = sum(len(v["negativeChecks"]) for v in run["vectors"])
    print(f"SHRINCS: {len(run['vectors'])} reference vectors verified.")
    print(f"P-521: {cases['valid']} valid cases accepted and {cases['invalid']} invalid cases rejected.")
    print(f"Hybrid: {len(run['vectors'])} valid pairs accepted and {controls} negative controls rejected.")
    print("Median CPU verification time (ms)")
    print(f"{'Vector':<20} {'SHRINCS':>8} {'P-521':>8} {'Hybrid':>8}")
    for row in run["vectors"]:
        medians = " ".join(f"{row['medianMs'][mode]:8.2f}" for mode in MODES)
        print(f"{row['vector']:<20} {medians}")
    print(f"Raw measurements saved to {destination}")


if __name__ == "__main__":
    main()
