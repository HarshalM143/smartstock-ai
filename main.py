from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select, func
from .db import Base, engine, get_db
from . import models, schemas
from .config import settings
from .recommender import recommend

app=FastAPI(title="SmartStock AI API", version="1.0.0", description="Explainable warehouse inventory rebalancing and planner-controlled transfers")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(',') if x.strip()], allow_credentials=False, allow_methods=["GET","POST"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    with next(get_db()) as db:
        if db.scalar(select(func.count(models.Warehouse.id)))==0: seed(db)

def seed(db):
    a=models.Warehouse(code="WH-A",name="Warehouse A",location="North region")
    b=models.Warehouse(code="WH-B",name="Warehouse B",location="South region")
    db.add_all([a,b]); db.flush()
    db.add_all([models.Inventory(warehouse_id=a.id,sku="SKU-1001",product_name="Everyday Essentials",on_hand=1200,demand=400,minimum_stock=0,unit_cost=120,lead_time_days=2), models.Inventory(warehouse_id=b.id,sku="SKU-1001",product_name="Everyday Essentials",on_hand=100,demand=600,minimum_stock=0,unit_cost=120,lead_time_days=3)])
    db.commit()

@app.get("/health")
def health(): return {"status":"ok","service":"smartstock-api"}

@app.get("/api/kpis")
def kpis(db:Session=Depends(get_db)):
    rows=db.scalars(select(models.Inventory)).all()
    transfers=db.scalars(select(models.Transfer)).all()
    total_on_hand=sum(x.on_hand for x in rows)
    excess=sum(max(0,x.on_hand-x.demand-x.minimum_stock) for x in rows)
    shortage=sum(max(0,x.demand+x.minimum_stock-x.on_hand) for x in rows)
    open_transfers=sum(t.status not in ("received","rejected","cancelled") for t in transfers)
    pending=sum(t.status=="pending_approval" for t in transfers)
    in_transit=sum(t.status=="in_transit" for t in transfers)
    return {"total_on_hand":total_on_hand,"transferable_excess":excess,"demand_gap":shortage,"open_transfers":open_transfers,"pending_approvals":pending,"in_transit":in_transit,"sku_locations":len(rows)}

@app.get("/api/alerts")
def alerts(db:Session=Depends(get_db)):
    rows=db.scalars(select(models.Inventory).options(joinedload(models.Inventory.warehouse))).all()
    items=[]
    for x in rows:
        net=x.on_hand-x.demand-x.minimum_stock
        if net < 0:
            items.append({"severity":"critical","type":"stock_shortage","sku":x.sku,"product_name":x.product_name,"warehouse":x.warehouse.code,"quantity":abs(net),"message":f"{x.warehouse.code} is short by {abs(net)} units against demand and minimum stock."})
        elif net == 0:
            items.append({"severity":"warning","type":"no_buffer","sku":x.sku,"product_name":x.product_name,"warehouse":x.warehouse.code,"quantity":0,"message":f"{x.warehouse.code} has no transferable buffer for {x.sku}."})
    pending=db.scalar(select(func.count(models.Transfer.id)).where(models.Transfer.status=="pending_approval")) or 0
    if pending:
        items.append({"severity":"info","type":"approval_queue","sku":None,"product_name":None,"warehouse":None,"quantity":pending,"message":f"{pending} transfer request(s) are waiting for planner approval."})
    return items

@app.get("/api/forecast")
def forecast(db:Session=Depends(get_db)):
    """Simple transparent demand coverage proxy; demand is treated as a 30-day planning-period estimate."""
    rows=db.scalars(select(models.Inventory).options(joinedload(models.Inventory.warehouse))).all()
    result=[]
    for x in rows:
        daily=max(x.demand/30, 0.01)
        cover=round(x.on_hand/daily,1)
        result.append({"sku":x.sku,"product_name":x.product_name,"warehouse":x.warehouse.code,"on_hand":x.on_hand,"planning_period_demand":x.demand,"estimated_days_of_cover":cover,"status":"critical" if cover < 7 else "watch" if cover < 14 else "healthy"})
    return result

@app.get("/api/warehouses")
def warehouses(db:Session=Depends(get_db)):
    return [{"id":w.id,"code":w.code,"name":w.name,"location":w.location} for w in db.scalars(select(models.Warehouse).order_by(models.Warehouse.code)).all()]
@app.get("/api/inventory")
def inventory(db:Session=Depends(get_db)):
    rows=db.scalars(select(models.Inventory).options(joinedload(models.Inventory.warehouse)).order_by(models.Inventory.sku,models.Inventory.warehouse_id)).all()
    return [{"id":r.id,"sku":r.sku,"product_name":r.product_name,"on_hand":r.on_hand,"demand":r.demand,"minimum_stock":r.minimum_stock,"unit_cost":r.unit_cost,"lead_time_days":r.lead_time_days,"warehouse_code":r.warehouse.code,"warehouse_name":r.warehouse.name,"net_position":r.on_hand-r.demand-r.minimum_stock} for r in rows]
@app.get("/api/recommendations")
def recommendations(db:Session=Depends(get_db)):
    rows=db.scalars(select(models.Inventory).options(joinedload(models.Inventory.warehouse))).all()
    return [vars(r) | {} for r in []] if not rows else [{"sku":r.sku,"product_name":r.product_name,"source_warehouse":r.source_code,"destination_warehouse":r.dest_code,"quantity":r.quantity,"estimated_cost":r.estimated_cost,"lead_time_days":r.lead_time_days,"explanation":r.explanation,"confidence":r.confidence,"source_warehouse_id":r.source_id,"destination_warehouse_id":r.dest_id} for r in recommend(rows)]
@app.get("/api/transfers")
def transfers(db:Session=Depends(get_db)):
    return [{"id":t.id,"sku":t.sku,"product_name":t.product_name,"source_warehouse_id":t.source_warehouse_id,"destination_warehouse_id":t.destination_warehouse_id,"quantity":t.quantity,"status":t.status,"estimated_cost":t.estimated_cost,"rationale":t.rationale,"created_at":t.created_at} for t in db.scalars(select(models.Transfer).order_by(models.Transfer.id.desc())).all()]
@app.post("/api/transfers",status_code=201)
def create_transfer(payload:schemas.TransferCreate,db:Session=Depends(get_db)):
    src=db.get(models.Warehouse,payload.source_warehouse_id); dst=db.get(models.Warehouse,payload.destination_warehouse_id)
    if not src or not dst or src.id==dst.id: raise HTTPException(400,"Choose two different valid warehouses")
    row=db.scalar(select(models.Inventory).where(models.Inventory.sku==payload.sku,models.Inventory.warehouse_id==src.id))
    if not row or row.on_hand-row.demand-row.minimum_stock < payload.quantity: raise HTTPException(409,"Transfer exceeds source available excess")
    t=models.Transfer(**payload.model_dump(),status="pending_approval"); db.add(t); db.flush(); db.add(models.AuditEvent(transfer_id=t.id,action="created",note="Transfer proposal submitted for planner approval")); db.commit(); db.refresh(t)
    return {"id":t.id,"status":t.status,"sku":t.sku,"quantity":t.quantity}
@app.post("/api/transfers/{transfer_id}/decision")
def decide(transfer_id:int,decision:str,body:schemas.Decision,db:Session=Depends(get_db)):
    if decision not in ("approve","reject"): raise HTTPException(400,"Decision must be approve or reject")
    t=db.get(models.Transfer,transfer_id)
    if not t: raise HTTPException(404,"Transfer not found")
    if t.status!="pending_approval": raise HTTPException(409,"Only pending transfers can be decided")
    t.status="planned" if decision=="approve" else "rejected"
    db.add(models.AuditEvent(transfer_id=t.id,action=decision,note=body.note)); db.commit()
    return {"id":t.id,"status":t.status}
@app.post("/api/transfers/{transfer_id}/status")
def update_status(transfer_id:int,status:str,db:Session=Depends(get_db)):
    allowed={"planned":"in_transit","in_transit":"received"}
    t=db.get(models.Transfer,transfer_id)
    if not t: raise HTTPException(404,"Transfer not found")
    if allowed.get(t.status)!=status: raise HTTPException(409,"Invalid status transition")
    t.status=status; db.add(models.AuditEvent(transfer_id=t.id,action="status_changed",note=f"Status changed to {status}")); db.commit()
    return {"id":t.id,"status":t.status}
@app.get("/api/audit")
def audit(db:Session=Depends(get_db)):
    return [{"id":e.id,"transfer_id":e.transfer_id,"action":e.action,"actor":e.actor,"note":e.note,"created_at":e.created_at} for e in db.scalars(select(models.AuditEvent).order_by(models.AuditEvent.id.desc()).limit(100)).all()]
