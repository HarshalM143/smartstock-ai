from types import SimpleNamespace
from app.recommender import recommend

def test_recommendation_caps_to_shortage_and_surplus():
    a=SimpleNamespace(sku="X",product_name="Item",warehouse_id=1,warehouse=SimpleNamespace(code="A"),on_hand=1200,demand=400,minimum_stock=0,unit_cost=10,lead_time_days=2)
    b=SimpleNamespace(sku="X",product_name="Item",warehouse_id=2,warehouse=SimpleNamespace(code="B"),on_hand=100,demand=600,minimum_stock=0,unit_cost=10,lead_time_days=3)
    result=recommend([a,b])
    assert len(result)==1
    assert result[0].quantity==500
    assert result[0].source_code=="A" and result[0].dest_code=="B"

def test_no_transfer_when_no_surplus():
    a=SimpleNamespace(sku="X",product_name="Item",warehouse_id=1,warehouse=SimpleNamespace(code="A"),on_hand=10,demand=10,minimum_stock=0,unit_cost=10,lead_time_days=1)
    assert recommend([a])==[]
