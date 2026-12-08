# Architecture and decision logic

The UI reads warehouse, inventory, recommendation, transfer and audit endpoints from FastAPI. The recommendation engine groups stock by SKU, calculates transferable surplus as `max(0, on_hand - demand - minimum_stock)` and shortage as `max(0, demand + minimum_stock - on_hand)`, then pairs surplus with shortage across different warehouses. Quantity is capped at the lesser of source surplus and destination shortage.

Estimated cost is a demo heuristic: `quantity × unit_cost × 1.5% + quantity × ₹2.50 × max(lead_time_days)`. Replace this with contracted lane rates, handling, tax, capacity and service-level data before operational use.

Transfer lifecycle: `pending_approval → planned → in_transit → received`; rejection is terminal. Invalid transitions are rejected by the API. Every create/decision/status change creates an audit event.
