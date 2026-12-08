# Run the QZERO desktop node

Use your CPU or GPU to contribute a batch, watch it appear on the network globe, and verify its receipt.

## 1. Download and extract

Install Node.js 22.13 or newer. Download the [desktop client](https://qzero.207-246-83-12.sslip.io/qzero-desktop.tgz) and open a terminal in the folder containing the archive. Extract into a fresh folder when upgrading. The same [client and guide are on GitHub](https://github.com/Desmen19/qzero-research/tree/main/desktop).

```sh
mkdir qzero-client
tar -xzf qzero-desktop.tgz -C qzero-client
cd qzero-client/qzero-desktop
node --version
node node.js --help
```

## 2. Run your first public batch

Start with one CPU job. The client includes its CPU workloads.

```sh
node node.js run --public
```

For GPU work, install the optional native WebGPU runtime once in the extracted folder. Try one GPU batch before starting a longer run.

```sh
npm ci --include=optional
node node.js run --public --mode gpu --jobs 1
```

To repeat the 50-batch GPU run on the public network:

```sh
node node.js run --public --mode gpu --jobs 50
```

The client handles one assignment at a time and waits two seconds between jobs. Press **Ctrl+C** to stop early. Closing the website leaves the terminal client running.

## 3. Find and verify your work

Open the network URL printed at startup. For a public run, watch the [live globe](https://qzero.207-246-83-12.sslip.io/workspace#network). Its markers show the 12 most recent accepted jobs. A short session can finish between screen updates.

Each accepted job prints its ID, campaign, mode, unit count, device-reported milliseconds and a `receiptUrl`. Open that URL and choose **Verify this receipt**. Choose **Session report through this job** on the last receipt to see the entire run. After the session ends, its receipts are still available.

## Command reference

| Argument | What it does |
| --- | --- |
| `run` | Starts a session. Running the client without a command displays help. |
| `--public` | Sends work to the public QZERO website. Choose this to appear on the public globe. |
| `--pilot` | Connects to the configured private Windows pilot at `https://localhost:5275`. Its receipts appear on that workstation’s pilot site. |
| `--url ORIGIN` | Selects a custom coordinator, such as `http://127.0.0.1:3000`. Supply only the origin. Remote hosts require HTTPS. |
| `--campaign ID` | Selects the workload. The default is `ring-v1`. See the campaign list below. |
| `--mode cpu` or `--mode gpu` | CPU is the default and supports all four campaigns. GPU requires the native runtime, a compatible physical adapter and `ring-v1`. |
| `--jobs COUNT` | Accepts an integer from 1 to 100. The default is 1. The session exits after the requested jobs. |
| `--hardware "LABEL"` | Optional public label, up to 80 characters. For example, `--hardware "Radeon RX 9070 GRE"`. The GPU adapter description printed at startup stays local unless you supply a label. |
| `--help`, `-h` | Prints usage and exits. |

Choose one destination per run. With no destination flag, the client uses the local development coordinator at `http://127.0.0.1:3000`.

### Campaigns

| ID | Work per job | Mode |
| --- | --- | --- |
| `ring-v1` | Multiply 32 pairs of polynomials in the ring used by ML-KEM. | CPU or GPU |
| `kem-v1` | Generate a disposable ML-KEM-768 key pair and check an encapsulation and decapsulation. | CPU |
| `dsa-v1` | Generate a disposable ML-DSA-65 key pair and sign a coordinator challenge. | CPU |
| `falcon-v1` | Generate a disposable Falcon-512 key pair and sign a coordinator challenge. | CPU |

For example, `node node.js run --public --campaign kem-v1 --jobs 3` runs three public CPU jobs.

### Private HTTPS settings

For a custom HTTPS coordinator, `QZERO_CLIENT_CA` is the path to its trusted CA certificate. `QZERO_CLIENT_PASSWORD_FILE` is the path to a file containing the password for the coordinator’s research account. Set these only for the intended private host. The public coordinator uses standard HTTPS certificate validation and ignores both settings. The Windows pilot uses its configured local certificate.

## Troubleshooting

- **The public globe looks idle.** Check the coordinator URL printed at startup. To contribute publicly, run with `--public`. A local or pilot run keeps its receipts on its own coordinator.
- **The client reports an unknown public option.** Download and extract the updated archive, then run `node node.js --help` inside the new folder.
- **The native GPU runtime or adapter is unavailable.** Run `npm ci --include=optional` in the extracted folder and confirm the GPU driver supports WebGPU. CPU mode works with the included dependencies.
- **A result request was interrupted.** A coordinator may already have accepted the result. Check the explorer before repeating the batch.
