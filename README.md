# SmartStock AI — Intelligent Warehouse Inventory Rebalancing

A portfolio-ready full-stack starter for identifying inventory imbalance, generating explainable transfer recommendations, approving transfers, and tracking execution.

## Scenario from the supplied SCM infographic
- Warehouse A: on-hand 1,200; demand 400; available excess 800.
- Warehouse B: on-hand 100; demand 600; shortage 500.
- Suggested move: transfer 500 units from A to B, subject to planner approval and operational checks.

The sample numbers are seeded demo data, not live supply-chain data. Recommendations are deterministic and explainable; no stock is moved automatically.

## Stack
- API: FastAPI, SQLAlchemy 2, Pydantic, SQLite by default / PostgreSQL in Docker
- UI: React + Vite
- Delivery: Docker Compose, GitHub Actions, pytest

## Quick start (Docker)
1. Copy `.env.example` to `.env` and change the secret values.
2. Run `docker compose up --build`.
3. UI: http://localhost:8080 · API docs: http://localhost:8000/docs · Health: http://localhost:8000/health

## Local API development
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Local UI development
```bash
cd frontend
npm install
npm run dev
```
Set `VITE_API_URL=http://localhost:8000` if needed.

## Expanded capabilities
- Network KPI endpoint for total on-hand, transferable excess, demand gap, open transfers, pending approvals, and in-transit transfers.
- Exception alerts for shortages, zero-buffer inventory, and pending planner approvals.
- Inventory coverage estimate using an explicitly documented 30-day demand assumption; this is a transparent heuristic, not an ML forecast.
- Responsive planner views for alerts and estimated days of cover.
- Transfer lifecycle remains planner-controlled and audit logged.

## Additional API endpoints
- `GET /api/kpis` — network-level operational metrics.
- `GET /api/alerts` — current inventory and approval exceptions.
- `GET /api/forecast` — estimated days of cover per warehouse/SKU, assuming `demand` is a 30-day planning-period estimate.

## Main workflow
1. Review inventory by warehouse and SKU.
2. Generate recommendations using surplus, shortage, minimum stock, demand, lead time, and transfer cost.
3. Review the explanation and submit a transfer proposal.
4. Planner approves or rejects it.
5. Approved transfers move through `planned → in_transit → received` with audit events.

## Interpretation and limitations
The `demand` field in the sample data has no inherent time unit. The days-of-cover view therefore states an explicit assumption that it represents a 30-day planning period. Replace this heuristic with dated sales history, seasonality, promotions, service-level targets, and a validated forecasting model before operational use. Alerts are derived from current demo inventory and are not connected to live ERP/WMS feeds.

## Important production work still required
This is a production-oriented portfolio starter, not a certified production system. Before real deployment, add enterprise SSO/RBAC, tenant isolation, secrets manager, migrations, database backups/restore tests, observability, rate limiting, CSRF strategy if cookie auth is introduced, security review, real ERP/WMS integrations, idempotent event processing, and load tests. Demo endpoints are intentionally unauthenticated and must be protected before exposure to the public internet.
