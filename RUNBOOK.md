# PRISM-Ads Reproduction Runbook

Use sections 1 and 3 to test the public checkout. The v2.2 study is closed. A new scientific
run requires a separate workspace, a new freeze and a new locked run identity.

## 1. Repository setup

Requirements: Windows or a compatible Python environment, Python 3.12, Git, sufficient local disk
for roughly 1 GB of compressed source data plus multi-GB derived layers, and acceptance of the
upstream Criteo data terms. Python 3.13 is intentionally unsupported.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

The recorded environment used DuckDB 1.5.5, dp-accounting 0.6.0, NumPy 2.5.2, PyArrow 23.0.1,
Pyro 1.9.1, scikit-learn 1.9.0, SciPy 1.18.1, and PyTorch 2.14.0+cu130. `pyproject.toml` contains
compatible bounded ranges; the CUDA build is platform-specific and is not assumed by CPU CI.

## 2. Public dataset acquisition

Review `docs/DATA_LICENSES.md` and obtain the two official Criteo research releases. The downloader
uses Python `urllib` HTTPS, validates response type/archive integrity, resumes partial transfers,
and records bytes and SHA-256 identities.

```powershell
.\.venv\Scripts\python.exe -m prism_ads.data.downloader --dataset T1 --root .
.\.venv\Scripts\python.exe -m prism_ads.data.downloader --dataset T2 --root .
```

Raw and derived data remain local and Git-ignored. Expected source metadata and hashes are in
`data/manifests/`; a mismatch must be investigated, never silently accepted.

## 3. CPU smoke and quality checks

The public [CI workflow](.github/workflows/ci.yml) uses local fixtures and published results.
It excludes the two tests that require the original evidence workspace. Both remain mandatory
for full verification in section 4.

```powershell
$env:PYTHONHASHSEED="0"
.\.venv\Scripts\python.exe -m coverage run --branch -m pytest -q -k "not test_repository_controller_verifies and not test_repository_freeze_manifest"
.\.venv\Scripts\python.exe -m coverage report --fail-under=80
.\.venv\Scripts\python.exe -m ruff check src tests tools
.\.venv\Scripts\python.exe -m mypy src tools
```

### Pyro compatibility

The Windows CPU tests passed with PyTorch 2.15.0 and Pyro 1.9.2. Pyro imports `torch.jit.script` during test collection, which fails on PyTorch 2.16.0. The package bounds preserve the tested combination. The original GPU environment remains documented above.

## 4. Full scientific reproduction

Read `docs/MASTER_SPEC_V2.md`, `PROJECT_STATE.json`, the phase ledger, receipts, and active freeze
before any full run. The released state is complete at P17. Keep the registered evidence intact
and use a separate workspace for new runs.

For an existing evidence workspace, inspect the state and verify the registered files:

```powershell
.\.venv\Scripts\python.exe -m prism_ads.pipeline status
.\.venv\Scripts\python.exe -m prism_ads.pipeline verify
.\.venv\Scripts\python.exe -m pytest -q
```

The [controller](src/prism_ads/pipeline/controller.py) checks every path and SHA-256 in
[`ARTIFACT_REGISTRY.json`](ARTIFACT_REGISTRY.json). The release tracks 72 of 94 registered
files. A fresh checkout will report the other 22 as missing, including the Criteo archives,
sealed truth and locked predictions. Downloading the two source archives alone is insufficient.
Some published files also differ from the registered bytes. Use the original evidence for
strict checks and investigate any mismatch. Never update the stored hashes to match a checkout.

The [phase commands](src/prism_ads/pipeline/__main__.py) check readiness. A `READY` response
does not execute a phase, and the controller rejects phases other than the one in the saved state.
For a new reproduction, consult the registry's `generation_command` entries and check the inputs
and outputs against each phase receipt. For example, after verifying both raw files in
`data/raw/` against the [P03 receipt](artifacts/receipts/P03.json), P03 used
`.\.venv\Scripts\python.exe -m prism_ads.warehouse.preprocess --root .` from the repository root
to build the warehouse. Use a clean copy because this step writes manifests and replaces the
DuckDB catalog.

Some registry entries describe historical operations, including the P00 copy of the specification.
The registered specification is already present at `docs/MASTER_SPEC_V2.md`.

The recorded primary used an RTX 4090 Laptop GPU, PyTorch 2.14.0+cu130, 30 SVI fits, 500 posterior
draws per fit, and 1,000 nested campaign bootstraps. Primary plus secondary GPU fitting consumed
about 6,053 seconds, excluding acquisition and data preparation. Treat full reproduction as a
multi-hour, high-memory workflow—not a quickstart. Deterministic privacy, sampling, assignment,
outcome, and optimization seeds are fixed in the protocols and receipts.

GPU qualification requires a CUDA-visible PyTorch build and a synchronized tensor operation on
the intended device. A CPU-only environment is supported for tests and repository verification,
not for claiming reproduction of recorded GPU runtimes.

## 5. Reports and dashboard

Open `dashboard/index.html` directly in a browser; it is static and sends no data. Read
`reports/FINAL_STATUS.md` and `reports/CLAIM_LEDGER.md` before reusing a quantitative statement.
Regenerate presentation-only figures from existing locked local artifacts with:

```powershell
.\.venv\Scripts\python.exe -m prism_ads.reporting.release_figures --root .
```

This does not regenerate locked evidence. The canonical Parquet is intentionally excluded from Git
and must be reproduced or restored locally with its registered SHA-256 identity.
