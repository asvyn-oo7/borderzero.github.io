# BORDER-ZERO

Sealed carbon receipts for Indian steel exporters under EU CBAM.
Embedded emissions, CBAM cost forecast, anomaly detection, abatement tips, and a signed PDF with QR verification.

## Run in VS Code
```bash
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. Click "Check a batch" (sample data is pre-filled), then download the PDF.
Run tests: `pytest`

## Structure
- `app/engine` emissions maths and CBAM cost (rule-based, no ML)
- `app/ml` Isolation Forest + z-score anomalies, abatement ranking
- `app/receipt` SHA-256 + Ed25519 sealing, PDF and QR
- `app/data/factors.json` all emission factors and the CBAM phase-in schedule (versioned)

## Before real use
Factors are illustrative. Replace them with the Commission's current default values and verified plant data.
Actual emissions need an accredited verifier for a real CBAM filing. Receipts are labelled pre-verification estimates.
`app/data/seal_key.pem` is generated on first run: keep it private and out of git.
