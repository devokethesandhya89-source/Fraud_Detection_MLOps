# End-to-End Fraud Detection System

PaySim fraud classification with a reproducible training pipeline, a FastAPI
prediction service, SQLite prediction history, monitoring endpoints, and a
React/Vite dashboard. The application uses the real PaySim CSV supplied by the
operator; it never fabricates production predictions or training data.

## Dataset

Expected file:

```text
data/raw/PS_20174392719_1491204439457_log.csv
```

Download the PaySim 1 dataset from
[Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1), accept its terms, and
place the unmodified CSV at the path above. Do not commit the large dataset or
replace it with a sample. Training and EDA fail with an explicit message if it
is missing or does not have the expected PaySim columns.

## Model workflow

1. `ml.data.ingestion` reads and checks the source CSV; `scripts.eda` writes
   class/type distributions and a summary under `artifacts/reports/`, plus
   class-balance and transaction-type charts under `artifacts/plots/`.
2. Training validates labels and numeric fields, engineers balance errors,
   stratifies into 60% training / 20% validation / 20% test sets, and fits all
   preprocessing only on the training fold.
3. Logistic Regression and Random Forest are compared; XGBoost is included when
   installed. Class weights address imbalance. Optional `--smote` applies
   SMOTENC to the training fold only.
4. Validation data selects an F1 threshold and PR-AUC selects the candidate.
   Held-out test metrics are reported separately. A candidate is promoted only
   if its metrics pass validation and do not regress PR-AUC or recall versus an
   existing validated production model. Candidates and reports are retained.
5. MLflow logs model parameters, metrics, and artifacts to a local SQLite
   tracking store by default. Local Joblib and JSON artifacts are still
   written; a missing MLflow dependency is reported rather than silently
   claiming a tracking run.

The default training cap is 300,000 rows sampled from across the full dataset
with class proportions preserved, so fraud examples are not accidentally
excluded by reading only the first rows. Use `--max-rows 0` only after changing
the code/config; the supported loader expects a positive cap or `None`.

## Setup (Windows PowerShell)

From the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

The `.env` file is local configuration and is ignored by Git. The command above
creates it only when absent and does not overwrite an existing `.env`.

### EDA and train

```powershell
python -m scripts.eda
python -m ml.models.train --max-rows 300000
```

For the optional training-only SMOTENC path:

```powershell
python -m ml.models.train --max-rows 300000 --smote
```

Model candidates are saved under `models/candidates/`; a validated production
model is saved under `models/production/model.joblib`. Test metrics are written
to `artifacts/metrics/evaluation.json`. The generated training-fold reference
sample lives at `data/reference/reference.csv`.

### Run the backend

In a separate PowerShell terminal:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: <http://127.0.0.1:8000/docs>  
Health: <http://127.0.0.1:8000/health>

Prediction requests return HTTP 503 until a production model exists. Useful
routes are `POST /api/predictions`, `POST /api/predictions/batch`,
`GET /api/transactions`, `GET /api/analytics`, `GET /api/model`,
`GET /api/model/metrics`, `GET /api/monitoring`, and
`POST /api/model/retrain`. Retraining and rollback are disabled by default;
set `ENABLE_RETRAINING=true` only in a controlled environment. Candidate
validation runs before promotion. `POST /api/model/rollback` swaps the current
and previous production artifacts if a prior version exists.

### Run the dashboard

In another PowerShell terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Dashboard: <http://localhost:5173> (or the next available Vite port). The UI reads analytics, model metadata,
monitoring, prediction history, and retraining status from the API. Empty,
loading, and API error states are explicit.

### Tests

From the repository root:

```powershell
python -m pytest tests backend\tests -q
```

### Docker Compose

Create `.env` from `.env.example` only if needed (see setup), then from the
repository root:

```powershell
docker compose up --build
```

Dashboard: <http://localhost:5173>  
API docs: <http://localhost:8000/docs>  
Health: <http://localhost:8000/health>

Compose mounts local `models/`, `data/`, and `artifacts/` directories. Train on
the host first so the backend can load the real model. The raw dataset is
excluded from the Docker build context but remains available through the data
volume.

## API examples

```powershell
$transaction = @{
  step = 1; type = "TRANSFER"; amount = 100.0
  nameOrig = "C123"; oldbalanceOrg = 200.0; newbalanceOrig = 100.0
  nameDest = "M456"; oldbalanceDest = 0.0; newbalanceDest = 100.0
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/predictions `
  -ContentType "application/json" -Body $transaction
```

All predictions are persisted to the SQLite database configured by
`DATABASE_URL`. Monitoring compares recent prediction rate with the older
recorded window and, after training, compares input `step` and `amount` PSI
against the real training-fold reference sample. Without reference data the API
reports drift as unavailable instead of inventing a baseline.

## Layout

- `ml/`: validated ingestion, preprocessing, features, estimator training,
  evaluation, and threshold selection.
- `backend/app/`: FastAPI routes, Pydantic schemas, SQLAlchemy/SQLite,
  predictions, analytics, model metadata, and monitoring.
- `mlops/`: candidate validation, drift metrics, and controlled retraining.
- `frontend/`: API-connected dashboard.
- `tests/`: unit and integration coverage; GitHub Actions runs tests and builds
  the frontend.