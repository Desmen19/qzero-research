"""Replay the fixed Phase 10 CPU experiment. The first run caches pinned upstream inputs."""
import argparse
import csv
import hashlib
import json
import os
import platform
import statistics
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

import cryptography
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.backends.openssl.backend import backend

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".data" / "signature-inputs"
DRAFT = "f6ec72bce4835a4b881a759c464c34c1aeb6d7a8"
WYCHEPROOF = "c0cfeee0654850a5f407628a00381e6e685227cd"
CSV_HASH = "d63891b6bbc7076b8e7b2b7e8c8e6a8ed346d45f1b2f77c2d37f49a9e21c364a"
LABELS = ["UXMSS leaf 1", "UXMSS leaf 3", "BXMSS leaf 23", "Stateless",
          "UXMSS leaf 65", "UXMSS leaf 255"]
PATHS = ("shrincs", "p521", "hybrid")


def pinned(url, digest):
    cached = CACHE / digest
    if cached.exists():
        data = cached.read_bytes()
    else:
        with urlopen(url, timeout=45) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Fingerprint mismatch for {url}")
    if not cached.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as temp:
            temp.write(data)
        os.replace(temp.name, cached)
    return data


def reference_vectors(work):
    base = f"https://raw.githubusercontent.com/SHRINCS/shrincs-bip/{DRAFT}/"
    (work / "impl").mkdir()
    (work / "impl/__init__.py").touch()
    for name, digest in [
        ("impl/shrincs.py", "b633a58f63d1799f6494209c64a6dea17445df847543540f632dffcf97d7d3dc"),
        ("gen_test_vectors.py", "2524c532a33bd34890d3d2201cffa20b6244515822907944fbdecbcc6d7a2e63"),
    ]:
        (work / name).write_bytes(pinned(base + name, digest))
    sys.path.insert(0, str(work))
    from gen_test_vectors import generate_signatures_valid_test_vectors
    from impl.shrincs import shrincs_verify
    # The upstream generator uses paths relative to its working directory.
    original = Path.cwd()
    try:
        os.chdir(work)
        (work / "test_vectors").mkdir()
        generate_signatures_valid_test_vectors()
    finally:
        os.chdir(original)
        sys.path.pop(0)
    vectors = work / "test_vectors/signatures_valid.csv"
    if hashlib.sha256(vectors.read_bytes()).hexdigest() != CSV_HASH:
        raise ValueError("Regenerated signature vectors differ from the upstream fingerprint")
    with vectors.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source)), shrincs_verify


def p521_key(spki):
    key = serialization.load_der_public_key(bytes.fromhex(spki))
    if not isinstance(key, ec.EllipticCurvePublicKey) or key.curve.name != "secp521r1":
        raise ValueError("Expected an ECDSA P-521 public key")
    return key


def classical(key, message, signature):
    try:
        key.verify(signature, message, ec.ECDSA(hashes.SHA512()))
        return True
    except InvalidSignature:
        return False


def check_wycheproof():
    name = "ecdsa_secp521r1_sha512_test.json"
    url = f"https://raw.githubusercontent.com/C2SP/wycheproof/{WYCHEPROOF}/testvectors_v1/{name}"
    vectors = json.loads(pinned(url, "0fa3bb09a2319242253028b53d555fb8ec2081d891271321205cdaeabb3eef3e"))
    counts = Counter()
    for group in vectors["testGroups"]:
        key = p521_key(group["publicKeyDer"])
        for case in group["tests"]:
            outcome = classical(key, bytes.fromhex(case["msg"]), bytes.fromhex(case["sig"]))
            verdict = case["result"]
            if verdict not in ("valid", "invalid", "acceptable"):
                raise ValueError(f"Unknown Wycheproof expectation {verdict}")
            if verdict != "acceptable" and outcome != (verdict == "valid"):
                raise ValueError(f"Wycheproof case {case['tcId']} expected {verdict}, got {outcome}")
            counts[verdict] += 1
    if sum(counts.values()) != vectors["numberOfTests"]:
        raise ValueError("Incomplete Wycheproof input")
    return dict(counts)


def hybrid(shrincs_verify, pk, ctx, key, message, hash_sig, ec_sig):
    hash_ok = shrincs_verify(message, hash_sig, ctx, pk)
    ec_ok = classical(key, message, ec_sig)
    return hash_ok and ec_ok


def measure(label, row, shrincs_verify, key, signatures):
    message, ctx, pk, hash_sig = (bytes.fromhex(row[k]) for k in ("message", "ctx", "pubkey", "signature"))
    ec_sig = signatures[message.hex()]

    def both(msg, hs, es):
        return hybrid(shrincs_verify, pk, ctx, key, msg, hs, es)

    other = message + b"!"
    if not classical(key, other, signatures[other.hex()]):
        raise ValueError("Invalid second-message control fixture")
    damaged = lambda value: value[:-1] + bytes([value[-1] ^ 1])
    controls = {
        "changedShrincs": both(message, damaged(hash_sig), ec_sig),
        "changedP521": both(message, hash_sig, damaged(ec_sig)),
        "changedMessage": both(other, hash_sig, ec_sig),
        "differentSignedMessages": both(message, hash_sig, signatures[other.hex()]),
    }
    if any(controls.values()):
        raise ValueError(f"{label} accepted an invalid hybrid input: {controls}")

    checks = (lambda: shrincs_verify(message, hash_sig, ctx, pk),
              lambda: classical(key, message, ec_sig),
              lambda: both(message, hash_sig, ec_sig))
    timings = {name: [] for name in PATHS}
    for round_index in range(11):
        for offset in range(3):
            index = (round_index + offset) % 3
            start = time.perf_counter_ns()
            ok = checks[index]()
            elapsed = time.perf_counter_ns() - start
            if not ok:
                raise ValueError(f"{label} failed {PATHS[index]}")
            if round_index >= 2:
                timings[PATHS[index]].append(elapsed)
    return {"vector": label, "signatureBytes": {"shrincs": len(hash_sig), "p521": len(ec_sig)},
            "negativeChecks": controls, "verificationNs": timings,
            "medianMs": {k: statistics.median(v) / 1e6 for k, v in timings.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save measurements as JSON")
    args = parser.parse_args()
    wycheproof = check_wycheproof()
    fixture = json.loads((ROOT / "reports/signatures-v1/p521.json").read_text())
    key = p521_key(fixture["publicKey"])
    sigs = {msg: bytes.fromhex(sig) for msg, sig in fixture["signatures"].items()}
    with tempfile.TemporaryDirectory() as tmp:
        rows, verify = reference_vectors(Path(tmp))
        results = [measure(label, row, verify, key, sigs) for label, row in zip(LABELS, rows, strict=True)]
    report = {"format": "qzero-signature-study-v1", "recordedAt": datetime.now(timezone.utc).isoformat(),
              "runtime": {"python": platform.python_version(), "cryptography": cryptography.__version__,
                          "openssl": backend.openssl_version_text(), "platform": platform.platform(),
                          "processor": platform.processor()},
              "shrincsRevision": DRAFT, "signatureCsvSha256": CSV_HASH,
              "wycheproofRevision": WYCHEPROOF, "wycheproof": wycheproof,
              "warmupsPerPath": 2, "measuredPerPath": 9, "vectors": results}
    output = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
