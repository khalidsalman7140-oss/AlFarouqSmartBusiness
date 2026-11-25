from pathlib import Path
import os
from sqlalchemy import create_engine, String, Integer, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from datetime import datetime

APP_DIR = Path(os.getenv("APPDATA", Path.home())) / "AlFarouqSmartBusiness"
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = APP_DIR / "alfarouq.db"
engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}", future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase): pass

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    barcode: Mapped[str] = mapped_column(String(100), default="", index=True)
    category: Mapped[str] = mapped_column(String(100), default="")
    buy_price: Mapped[float] = mapped_column(Float, default=0)
    sell_price: Mapped[float] = mapped_column(Float, default=0)
    quantity: Mapped[float] = mapped_column(Float, default=0)
    min_quantity: Mapped[float] = mapped_column(Float, default=0)

class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    total: Mapped[float] = mapped_column(Float)
    paid: Mapped[float] = mapped_column(Float)
    payment_method: Mapped[str] = mapped_column(String(30), default="نقدي")
    items: Mapped[list["SaleItem"]] = relationship(back_populates="sale", cascade="all, delete-orphan")

class SaleItem(Base):
    __tablename__ = "sale_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[float] = mapped_column(Float)
    unit_price: Mapped[float] = mapped_column(Float)
    unit_cost: Mapped[float] = mapped_column(Float)
    sale: Mapped["Sale"] = relationship(back_populates="items")

class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity_change: Mapped[float] = mapped_column(Float)
    reason: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(String(500), default="")

def init_db():
    Base.metadata.create_all(engine)

def dashboard_stats():
    with SessionLocal() as s:
        today = datetime.now().date()
        sales = s.query(Sale).filter(func.date(Sale.created_at) == today.isoformat()).all()
        total = sum(x.total for x in sales)
        profit = sum(sum((i.unit_price-i.unit_cost)*i.quantity for i in x.items) for x in sales)
        return {"sales": total, "profit": profit, "invoices": len(sales),
                "products": s.query(Product).count(),
                "low": s.query(Product).filter(Product.quantity <= Product.min_quantity).count()}

def backup_database(destination):
    import shutil
    if DB_PATH.exists():
        shutil.copy2(DB_PATH, destination)
        return True
    return False
