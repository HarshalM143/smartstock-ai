from pydantic import BaseModel, Field
from datetime import datetime

class InventoryOut(BaseModel):
    id:int; sku:str; product_name:str; on_hand:int; demand:int; minimum_stock:int; unit_cost:float; lead_time_days:int; warehouse_code:str; warehouse_name:str
    class Config: from_attributes=True
class Recommendation(BaseModel):
    sku:str; product_name:str; source_warehouse:str; destination_warehouse:str; quantity:int; estimated_cost:float; lead_time_days:int; explanation:str; confidence:str
class TransferCreate(BaseModel):
    sku:str; product_name:str; source_warehouse_id:int; destination_warehouse_id:int; quantity:int=Field(gt=0); estimated_cost:float=Field(ge=0); rationale:str
class TransferOut(BaseModel):
    id:int; sku:str; product_name:str; source_warehouse_id:int; destination_warehouse_id:int; quantity:int; status:str; estimated_cost:float; rationale:str; created_at:datetime
    class Config: from_attributes=True
class Decision(BaseModel): note:str="Reviewed by planner"
