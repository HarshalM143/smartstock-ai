# Operations checklist

- Configure a managed PostgreSQL instance and a secret manager.
- Set restrictive CORS origins; never expose demo endpoints without authentication and authorization.
- Add Alembic migrations before schema evolution; current demo bootstraps tables with SQLAlchemy metadata.
- Add role-based planner permissions and immutable audit storage.
- Add structured logs, metrics, tracing, alerting, backup/restore drills and deployment health checks.
- Integrate ERP/WMS inventory feeds with freshness timestamps and reconciliation.
- Validate recommendation quality with planners and test edge cases: stale data, partial shipments, reservations, lot/expiry constraints, transport capacity and transfer cancellation.
