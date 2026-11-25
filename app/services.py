from sqlalchemy import or_
from .db import SessionLocal, Product, Sale, SaleItem, StockMovement
from datetime import datetime, timedelta
from collections import defaultdict

def search_products(term=""):
    with SessionLocal() as s:
        q = s.query(Product)
        if term.strip():
            like = f"%{term.strip()}%"
            q = q.filter(or_(Product.name.ilike(like), Product.barcode.ilike(like)))
        return q.order_by(Product.name).all()

def save_product(data, product_id=None):
    with SessionLocal.begin() as s:
        p = s.get(Product, product_id) if product_id else Product()
        if p is None: raise ValueError("المنتج غير موجود")
        for key, value in data.items(): setattr(p, key, value)
        s.add(p)
        s.flush()
        return p.id

def delete_product(product_id):
    with SessionLocal.begin() as s:
        p = s.get(Product, product_id)
        if not p: raise ValueError("المنتج غير موجود")
        if s.query(SaleItem).filter_by(product_id=product_id).first():
            raise ValueError("لا يمكن حذف منتج له مبيعات سابقة؛ يمكنك تعديل بياناته بدلاً من ذلك")
        s.delete(p)

def make_sale(lines, paid, method="نقدي"):
    if not lines: raise ValueError("الفاتورة فارغة")
    with SessionLocal.begin() as s:
        total = 0
        prepared = []
        for product_id, qty in lines:
            if qty <= 0: raise ValueError("الكمية يجب أن تكون أكبر من صفر")
            p = s.get(Product, int(product_id))
            if not p: raise ValueError("يوجد منتج غير موجود")
            if p.quantity < qty: raise ValueError(f"المخزون غير كافٍ للمنتج: {p.name}")
            total += p.sell_price * qty
            prepared.append((p, qty))
        if paid < 0: raise ValueError("المبلغ المدفوع غير صحيح")
        sale = Sale(total=total, paid=paid, payment_method=method)
        s.add(sale)
        s.flush()
        for p, qty in prepared:
            p.quantity -= qty
            sale.items.append(SaleItem(product_id=p.id, product_name=p.name, quantity=qty,
                                       unit_price=p.sell_price, unit_cost=p.buy_price))
            s.add(StockMovement(product_id=p.id, quantity_change=-qty, reason="بيع"))
        return sale.id, total

def add_stock(product_id, qty, reason="توريد"):
    if qty <= 0: raise ValueError("الكمية يجب أن تكون أكبر من صفر")
    with SessionLocal.begin() as s:
        p = s.get(Product, product_id)
        if not p: raise ValueError("المنتج غير موجود")
        p.quantity += qty
        s.add(StockMovement(product_id=product_id, quantity_change=qty, reason=reason))

def sales_series(days=60):
    with SessionLocal() as s:
        start = datetime.now() - timedelta(days=days)
        rows = s.query(Sale).filter(Sale.created_at >= start).order_by(Sale.created_at).all()
        by_day = defaultdict(float)
        for r in rows: by_day[r.created_at.date().isoformat()] += r.total
        return dict(by_day)

def recent_sales(limit=10):
    with SessionLocal() as s:
        return s.query(Sale).order_by(Sale.created_at.desc()).limit(limit).all()
