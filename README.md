# QZERO research kit

Reproduce QZERO’s three CPU signature experiments or verify receipts from the ten-minute CPU/GPU workstation run.

## Contribute from your desktop

[Download the desktop node](https://github.com/Desmen19/qzero-research/raw/refs/heads/main/desktop/qzero-desktop.tgz) and follow the [setup and command guide](desktop/README.md). From the extracted folder, `node node.js run --public` submits one CPU batch and prints its public receipt link. The guide also covers native GPU setup, private coordinators and all command parameters.

## Reproduce the Phase 10 signature study

With Python 3.12 installed, open a terminal in this repository and run one command:

```sh
python reproduce.py
```

Use `python3.12 reproduce.py` on systems that name the executable by version, or `py -3.12 reproduce.py` with the Windows Python launcher. Python needs its standard `venv` and `ensurepip` modules. The command creates a local environment, installs the pinned binary dependencies, and downloads three fingerprint-checked upstream inputs on first use. Subsequent runs reuse that environment and cache.

| Experiment | Expected outcome |
| --- | --- |
| SHRINCS draft | Regenerate six signatures, match the upstream CSV fingerprint, and verify all six. |
| ECDSA P-521 with SHA-512 | Accept all 232 valid Wycheproof cases and reject all 310 invalid cases. Signatures use DER encoding. |
| SHRINCS + P-521 | Accept six signature pairs over the same message and reject all 24 negative controls, including signatures for different messages. |

The runner checks the outcomes against the published workstation report and prints a table of your CPU timings. It writes 162 fresh measurements to `.data/phase10-results.json` after the checks pass. Each vector gets two warm-up rounds and nine measured rounds per path, with rotating execution order. The SHRINCS timing uses the draft Python implementation and P-521 uses OpenSSL. Times vary with the machine and runtime.

The checked-in workstation JSON matches the live download byte for byte (SHA-256 `b1a9556619f11ace22ce8b9b63e34e99c5138b7a11594579ca073ce33da5f42f`). The adjacent P-521 fixture contains the public key and two signatures used by the experiment. [Workstation measurements](reports/signatures-v1/workstation.json) · [Live study](https://qzero.207-246-83-12.sslip.io/workspace#signature-study) · [Pinned SHRINCS draft](https://github.com/SHRINCS/shrincs-bip/tree/f6ec72bce4835a4b881a759c464c34c1aeb6d7a8) · [Pinned Wycheproof vectors](https://github.com/C2SP/wycheproof/blob/c0cfeee0654850a5f407628a00381e6e685227cd/testvectors_v1/ecdsa_secp521r1_sha512_test.json)

## Verify the 560 CPU/GPU receipts

In a ten-minute run on December 8, 2026, one workstation submitted 274 CPU batches and 286 GPU batches. Each receipt records a digest for 32 polynomial products. Replaying all 560 receipts checks 17,920 products.

Install Node.js 22.13 or later. From this folder, run the following command. It works offline and uses only the files in this repository.

```sh
npm test
```

The command checks the ZIP's SHA-256 against the release fingerprint before replay. A successful run prints `560 receipts verified offline; 17920 work units.`, the CPU and GPU session totals, and the archive fingerprint. Verification exits with a nonzero status if a check fails.

## Inspect the evidence

The ZIP contains `manifest.json` with the coordinator, sessions, sequence bounds, totals and proof-file hash. In `samples.json`, each receipt gives the job ID, input seed, execution mode and output digest. The verifier repeats the computation and compares the digest. Hardware labels and compute times are participant-reported. This experiment measures polynomial multiplication in the ring used by ML-KEM.

The pinned report covers sequences 174 through 733. Open **Show archive fingerprint** to compare the live site's value with this copy. The archive and standalone verifier were downloaded from that report. [Open the pinned report](https://qzero.207-246-83-12.sslip.io/workspace?campaign=ring-v1&through=733&session=834b8faf-5fcd%2C896082db-cd4f&after=173#snapshot)

| File | SHA-256 |
| --- | --- |
| `qzero-ring-v1-173-733.zip` | `1a5e3cf8e76bf1016bde203a03594a0d2390b04311a596df60f099e5c2595ff8` |
| `verify-run-archive.mjs` | `0b6c57a8282bae7b9126f9ec9caa98794a981e6fc3a582ff5b1374608e4826d7` |

The verifier bundles fflate and Noble libraries. Their license notices are in [licenses](licenses/).
