import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db import Base, Product
import app.services as services

@pytest.fixture(autouse=True)
def isolated_db(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}", future=True)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(services, "SessionLocal", TestSession)
    yield
    Base.metadata.drop_all(engine)
    engine.dispose()

def test_product_search_and_sale_updates_stock():
    pid=services.save_product(dict(name="ماء",barcode="123",category="مشروبات",buy_price=50,sell_price=70,quantity=5,min_quantity=1))
    assert services.search_products("123")[0].id == pid
    sale_id,total=services.make_sale([(pid,2)],140)
    assert sale_id > 0 and total == 140
    with services.SessionLocal() as s:
        assert s.get(Product,pid).quantity == 3

def test_prevent_overselling():
    pid=services.save_product(dict(name="خبز",barcode="",category="",buy_price=10,sell_price=15,quantity=1,min_quantity=0))
    with pytest.raises(ValueError):
        services.make_sale([(pid,2)],30)
    with services.SessionLocal() as s:
        assert s.get(Product,pid).quantity == 1
