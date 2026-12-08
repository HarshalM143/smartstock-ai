from dataclasses import dataclass

@dataclass
class Candidate:
    sku: str; product_name: str; source_id: int; source_code: str; dest_id: int; dest_code: str
    quantity: int; estimated_cost: float; lead_time_days: int; explanation: str; confidence: str

def recommend(rows):
    """Pair same-SKU surplus with shortage; never recommends more than either side can spare/absorb."""
    by_sku = {}
    for row in rows: by_sku.setdefault(row.sku, []).append(row)
    results=[]
    for sku, items in by_sku.items():
        surplus=[]; shortage=[]
        for x in items:
            available=max(0, x.on_hand - x.demand - x.minimum_stock)
            deficit=max(0, x.demand + x.minimum_stock - x.on_hand)
            if available: surplus.append((x,available))
            if deficit: shortage.append((x,deficit))
        for src, spare in surplus:
            for dst, need in shortage:
                if src.warehouse_id == dst.warehouse_id: continue
                qty=min(spare,need)
                if qty <= 0: continue
                cost=round(qty*src.unit_cost*0.015 + qty*2.5*max(src.lead_time_days, dst.lead_time_days),2)
                explain=(f"{src.warehouse.code} has {spare} transferable units after demand and minimum-stock protection; "
                         f"{dst.warehouse.code} needs {need} units to cover demand and minimum stock. "
                         f"Recommend {qty}; estimated logistics/handling cost ₹{cost:.2f}. Planner approval required.")
                confidence="high" if qty==need else "medium"
                results.append(Candidate(sku,src.product_name,src.warehouse_id,src.warehouse.code,dst.warehouse_id,dst.warehouse.code,qty,cost,max(src.lead_time_days,dst.lead_time_days),explain,confidence))
                spare-=qty; need-=qty
                if spare<=0: break
    return results
