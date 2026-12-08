# QZERO research kit

Replay a published QZERO experiment on your own computer. In a ten-minute run on December 8, 2026, one workstation submitted 274 CPU batches and 286 GPU batches. Each receipt records a digest for 32 polynomial products. Replaying all 560 receipts checks 17,920 products.

## Verify the run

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
