from datetime import date, timedelta
from .services import sales_series

def forecast_sales(days_ahead=7):
    """Transparent baseline forecast from recorded daily sales."""
    series = sales_series(90)
    if len(series) < 7:
        return {"ready": False, "message": "البيانات غير كافية. سجّل مبيعات في 7 أيام مختلفة على الأقل.", "values": []}
    vals = list(series.values())
    avg = sum(vals[-14:]) / min(len(vals), 14)
    start = date.today() + timedelta(days=1)
    return {
        "ready": True,
        "message": "تقدير أولي بمتوسط آخر الأيام المسجلة، وليس ضماناً للمبيعات المستقبلية.",
        "values": [((start + timedelta(days=i)).isoformat(), round(avg, 2)) for i in range(days_ahead)]
    }

def product_recommendations():
    from .db import SessionLocal, Product, SaleItem
    from sqlalchemy import func
    with SessionLocal() as s:
        products = s.query(Product).all()
        result = []
        for p in products:
            sold = s.query(func.coalesce(func.sum(SaleItem.quantity), 0)).filter(SaleItem.product_id == p.id).scalar()
            if p.quantity <= p.min_quantity:
                result.append(f"راجع إعادة طلب {p.name}: المتوفر {p.quantity:g} والحد الأدنى {p.min_quantity:g}.")
            elif sold == 0:
                result.append(f"لا توجد مبيعات مسجلة للمنتج {p.name} حتى الآن.")
        return result[:20]
