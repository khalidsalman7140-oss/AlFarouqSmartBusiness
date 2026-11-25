import sys, os, traceback
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox, QStackedWidget,
    QFormLayout, QDoubleSpinBox, QComboBox, QDialog, QDialogButtonBox, QHeaderView, QFileDialog,
    QTextEdit, QGroupBox)
from PySide6.QtCore import Qt
from .db import init_db, SessionLocal, Product, Sale, APP_DIR, DB_PATH, backup_database
from .services import search_products, save_product, delete_product, make_sale, add_stock, recent_sales
from .analytics import forecast_sales, product_recommendations

APP_STYLE = """
QWidget { font-family: 'Segoe UI'; font-size: 10pt; background: #f5f7fb; color: #1f2937; }
QPushButton { background: #176b5b; color: white; border: 0; border-radius: 7px; padding: 9px 16px; }
QPushButton:hover { background: #125748; }
QLineEdit, QDoubleSpinBox, QComboBox { background: white; border: 1px solid #d7dee8; border-radius: 6px; padding: 7px; }
QTableWidget { background: white; border: 1px solid #e2e8f0; gridline-color: #edf0f4; }
QHeaderView::section { background: #eaf0f4; padding: 8px; border: 0; font-weight: bold; }
QLabel#title { font-size: 20pt; font-weight: bold; color: #145548; }
QLabel#metric { background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; font-size: 15pt; font-weight: bold; }
"""

class ProductDialog(QDialog):
    def __init__(self, parent=None, product=None):
        super().__init__(parent); self.setWindowTitle("بيانات المنتج"); self.setMinimumWidth(360)
        self.product = product
        form = QFormLayout(self)
        self.name=QLineEdit(product.name if product else "")
        self.barcode=QLineEdit(product.barcode if product else "")
        self.category=QLineEdit(product.category if product else "")
        self.buy=QDoubleSpinBox(); self.buy.setMaximum(1e9); self.buy.setValue(product.buy_price if product else 0)
        self.sell=QDoubleSpinBox(); self.sell.setMaximum(1e9); self.sell.setValue(product.sell_price if product else 0)
        self.qty=QDoubleSpinBox(); self.qty.setMaximum(1e9); self.qty.setValue(product.quantity if product else 0)
        self.minimum=QDoubleSpinBox(); self.minimum.setMaximum(1e9); self.minimum.setValue(product.min_quantity if product else 0)
        for label, widget in [("اسم المنتج",self.name),("الباركود",self.barcode),("التصنيف",self.category),
                              ("سعر الشراء",self.buy),("سعر البيع",self.sell),("الكمية",self.qty),("حد التنبيه",self.minimum)]:
            form.addRow(label,widget)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
    def data(self):
        if not self.name.text().strip(): raise ValueError("اسم المنتج مطلوب")
        return dict(name=self.name.text().strip(), barcode=self.barcode.text().strip(),
                    category=self.category.text().strip(), buy_price=self.buy.value(),
                    sell_price=self.sell.value(), quantity=self.qty.value(), min_quantity=self.minimum.value())

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("الفاروق الذكي لإدارة المحلات"); self.resize(1180,760)
        self.cart={}
        base=QWidget(); self.setCentralWidget(base); root=QHBoxLayout(base)
        nav=QVBoxLayout(); brand=QLabel("الفاروق\nSMART BUSINESS"); brand.setObjectName("title"); nav.addWidget(brand)
        self.stack=QStackedWidget()
        pages=[("الرئيسية",self.dashboard_page),("المبيعات",self.sales_page),("المنتجات",self.products_page),
               ("المخزون",self.inventory_page),("التحليلات الذكية",self.analytics_page),("التقارير والإعدادات",self.reports_page)]
        for title, fn in pages:
            b=QPushButton(title); b.clicked.connect(lambda checked=False, f=fn: self.show_page(f)); nav.addWidget(b)
        nav.addStretch()
        diag=QPushButton("تشخيص المطور"); diag.clicked.connect(self.diagnostics); nav.addWidget(diag)
        root.addLayout(nav,1); root.addWidget(self.stack,5)
        self.pages={}
        for _,fn in pages:
            w=QWidget(); self.pages[fn]=w; self.stack.addWidget(w); fn(w)
        self.show_page(self.dashboard_page)
    def show_page(self, fn):
        self.stack.setCurrentWidget(self.pages[fn])
        if fn==self.dashboard_page: self.refresh_dashboard()
        elif fn==self.products_page: self.refresh_products()
        elif fn==self.inventory_page: self.refresh_inventory()
    def heading(self, page, title):
        lay=QVBoxLayout(page); h=QLabel(title); h.setObjectName("title"); lay.addWidget(h); return lay
    def dashboard_page(self,p):
        l=self.heading(p,"لوحة التحكم")
        self.metrics=QHBoxLayout(); l.addLayout(self.metrics)
        self.metric_labels=[]
        for _ in range(5):
            x=QLabel("—"); x.setObjectName("metric"); self.metric_labels.append(x); self.metrics.addWidget(x)
        self.recent=QTableWidget(0,4); self.recent.setHorizontalHeaderLabels(["رقم الفاتورة","التاريخ","الإجمالي","طريقة الدفع"])
        self.recent.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(QLabel("آخر المبيعات")); l.addWidget(self.recent)
        b=QPushButton("تحديث البيانات"); b.clicked.connect(self.refresh_dashboard); l.addWidget(b)
    def refresh_dashboard(self):
        from .db import dashboard_stats
        d=dashboard_stats()
        for label, text in zip(self.metric_labels,[f"مبيعات اليوم\n{d['sales']:.2f}",f"ربح تقريبي اليوم\n{d['profit']:.2f}",
             f"الفواتير\n{d['invoices']}",f"المنتجات\n{d['products']}",f"نواقص المخزون\n{d['low']}"]): label.setText(text)
        rows=recent_sales()
        self.recent.setRowCount(len(rows))
        for i,r in enumerate(rows):
            for j,v in enumerate([r.id,r.created_at.strftime("%Y-%m-%d %H:%M"),f"{r.total:.2f}",r.payment_method]):
                self.recent.setItem(i,j,QTableWidgetItem(str(v)))
    def products_page(self,p):
        l=self.heading(p,"المنتجات")
        row=QHBoxLayout(); self.product_search=QLineEdit(); self.product_search.setPlaceholderText("ابحث باسم المنتج أو الباركود...")
        self.product_search.textChanged.connect(self.refresh_products); row.addWidget(self.product_search)
        add=QPushButton("إضافة منتج"); add.clicked.connect(self.add_product); row.addWidget(add); l.addLayout(row)
        self.ptable=QTableWidget(0,7); self.ptable.setHorizontalHeaderLabels(["ID","المنتج","الباركود","التصنيف","شراء","بيع","الكمية"])
        self.ptable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.ptable)
        actions=QHBoxLayout()
        edit=QPushButton("تعديل المحدد"); edit.clicked.connect(self.edit_product)
        delete=QPushButton("حذف المحدد"); delete.clicked.connect(self.remove_product)
        actions.addWidget(edit); actions.addWidget(delete); l.addLayout(actions)
    def refresh_products(self):
        if not hasattr(self,"ptable"): return
        rows=search_products(self.product_search.text() if hasattr(self,"product_search") else "")
        self.ptable.setRowCount(len(rows))
        for i,p in enumerate(rows):
            vals=[p.id,p.name,p.barcode,p.category,f"{p.buy_price:.2f}",f"{p.sell_price:.2f}",f"{p.quantity:g}"]
            for j,v in enumerate(vals): self.ptable.setItem(i,j,QTableWidgetItem(str(v)))
    def selected_product(self):
        row=self.ptable.currentRow()
        if row<0: raise ValueError("حدد منتجاً أولاً")
        return int(self.ptable.item(row,0).text())
    def add_product(self):
        dlg=ProductDialog(self)
        if dlg.exec():
            try: save_product(dlg.data()); self.refresh_products(); self.refresh_dashboard()
            except Exception as e: QMessageBox.critical(self,"خطأ",str(e))
    def edit_product(self):
        try:
            pid=self.selected_product()
            with SessionLocal() as s: p=s.get(Product,pid)
            dlg=ProductDialog(self,p)
            if dlg.exec(): save_product(dlg.data(),pid); self.refresh_products()
        except Exception as e: QMessageBox.warning(self,"تنبيه",str(e))
    def remove_product(self):
        try:
            pid=self.selected_product()
            if QMessageBox.question(self,"تأكيد","هل تريد حذف المنتج؟") == QMessageBox.Yes:
                delete_product(pid); self.refresh_products()
        except Exception as e: QMessageBox.warning(self,"تنبيه",str(e))
    def sales_page(self,p):
        l=self.heading(p,"المبيعات")
        row=QHBoxLayout(); self.sale_search=QLineEdit(); self.sale_search.setPlaceholderText("ابحث عن منتج أو امسح الباركود")
        row.addWidget(self.sale_search); add=QPushButton("إضافة للسلة"); add.clicked.connect(self.add_to_cart); row.addWidget(add); l.addLayout(row)
        self.sale_table=QTableWidget(0,4); self.sale_table.setHorizontalHeaderLabels(["ID","المنتج","الكمية","السعر"]); self.sale_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.sale_table)
        row2=QHBoxLayout(); self.paid=QDoubleSpinBox(); self.paid.setMaximum(1e9); self.method=QComboBox(); self.method.addItems(["نقدي","تحويل","آجل"])
        self.total_label=QLabel("الإجمالي: 0.00"); finish=QPushButton("إتمام البيع"); finish.clicked.connect(self.finish_sale)
        remove=QPushButton("حذف من السلة"); remove.clicked.connect(self.remove_cart_item)
        row2.addWidget(QLabel("المدفوع")); row2.addWidget(self.paid); row2.addWidget(self.method); row2.addWidget(self.total_label); row2.addWidget(remove); row2.addWidget(finish); l.addLayout(row2)
        self.sale_search.returnPressed.connect(self.add_to_cart)
    def add_to_cart(self):
        term=self.sale_search.text().strip()
        if not term: return
        found=search_products(term)
        if not found: QMessageBox.information(self,"البحث","لم يتم العثور على المنتج"); return
        p=found[0]; self.cart[p.id]=self.cart.get(p.id,0)+1; self.sale_search.clear(); self.refresh_cart()
    def refresh_cart(self):
        self.sale_table.setRowCount(len(self.cart)); total=0
        with SessionLocal() as s:
            for i,(pid,qty) in enumerate(self.cart.items()):
                p=s.get(Product,pid)
                if p:
                    total += p.sell_price*qty
                    for j,v in enumerate([pid,p.name,qty,f"{p.sell_price:.2f}"]): self.sale_table.setItem(i,j,QTableWidgetItem(str(v)))
        self.total_label.setText(f"الإجمالي: {total:.2f}")
    def remove_cart_item(self):
        row=self.sale_table.currentRow()
        if row>=0:
            pid=int(self.sale_table.item(row,0).text()); self.cart.pop(pid,None); self.refresh_cart()
    def finish_sale(self):
        try:
            with SessionLocal() as session:
                total=sum((session.get(Product,pid).sell_price*qty) for pid,qty in self.cart.items())
            sale_id, total=make_sale(list(self.cart.items()),self.paid.value(),self.method.currentText())
            self.cart.clear(); self.refresh_cart(); self.refresh_dashboard()
            QMessageBox.information(self,"تم البيع",f"تم حفظ الفاتورة رقم {sale_id}\nالإجمالي: {total:.2f}")
        except Exception as e: QMessageBox.critical(self,"تعذر إتمام البيع",str(e))
    def inventory_page(self,p):
        l=self.heading(p,"المخزون")
        self.itable=QTableWidget(0,5); self.itable.setHorizontalHeaderLabels(["ID","المنتج","الكمية","حد التنبيه","الحالة"]); self.itable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.itable)
        row=QHBoxLayout(); self.stock_qty=QDoubleSpinBox(); self.stock_qty.setMaximum(1e9); b=QPushButton("إضافة كمية للمنتج المحدد"); b.clicked.connect(self.stock_add); row.addWidget(self.stock_qty); row.addWidget(b); l.addLayout(row)
    def refresh_inventory(self):
        with SessionLocal() as s: rows=s.query(Product).order_by(Product.name).all()
        self.itable.setRowCount(len(rows))
        for i,p in enumerate(rows):
            status="منخفض" if p.quantity<=p.min_quantity else "متوفر"
            for j,v in enumerate([p.id,p.name,p.quantity,p.min_quantity,status]): self.itable.setItem(i,j,QTableWidgetItem(str(v)))
    def stock_add(self):
        try:
            row=self.itable.currentRow()
            if row<0: raise ValueError("حدد منتجاً")
            add_stock(int(self.itable.item(row,0).text()),self.stock_qty.value())
            self.refresh_inventory(); self.refresh_dashboard()
        except Exception as e: QMessageBox.warning(self,"تنبيه",str(e))
    def analytics_page(self,p):
        l=self.heading(p,"التحليلات الذكية")
        self.analytics_text=QTextEdit(); self.analytics_text.setReadOnly(True); l.addWidget(self.analytics_text)
        b=QPushButton("تحليل البيانات الآن"); b.clicked.connect(self.run_analytics); l.addWidget(b)
        self.run_analytics()
    def run_analytics(self):
        f=forecast_sales()
        lines=["التنبؤ بالمبيعات:",f["message"]]
        if f["ready"]:
            lines += [f"{d}: {v:.2f}" for d,v in f["values"]]
        lines += ["","توصيات المخزون:"]
        lines += product_recommendations() or ["لا توجد توصيات حالياً."]
        self.analytics_text.setPlainText("\n".join(lines))
    def reports_page(self,p):
        l=self.heading(p,"التقارير والإعدادات")
        b=QPushButton("تصدير نسخة احتياطية من قاعدة البيانات"); b.clicked.connect(self.backup); l.addWidget(b)
        self.report_text=QTextEdit(); self.report_text.setReadOnly(True); l.addWidget(self.report_text)
        self.report_text.setPlainText(f"مكان قاعدة البيانات:\n{DB_PATH}\n\nبيانات البرنامج محفوظة محلياً على هذا الجهاز.")
    def backup(self):
        path,_=QFileDialog.getSaveFileName(self,"حفظ النسخة الاحتياطية","alfarouq-backup.db","Database (*.db)")
        if path:
            try: backup_database(path); QMessageBox.information(self,"النسخ الاحتياطي","تم إنشاء النسخة الاحتياطية")
            except Exception as e: QMessageBox.critical(self,"خطأ",str(e))
    def diagnostics(self):
        checks=[]
        try:
            with SessionLocal() as s: s.query(Product).limit(1).all()
            checks.append("✓ قاعدة البيانات متصلة")
        except Exception as e: checks.append("✗ قاعدة البيانات: "+str(e))
        checks += [f"✓ مسار البيانات: {APP_DIR}",f"✓ ملف قاعدة البيانات: {DB_PATH}",
                   f"✓ Python: {sys.version.split()[0]}",f"✓ PySide6: متاح"]
        from .analytics import forecast_sales
        f=forecast_sales()
        checks.append("✓ وحدة التحليلات تعمل" if f else "✗ وحدة التحليلات")
        QMessageBox.information(self,"Developer Diagnostics","\n".join(checks))

def main():
    init_db()
    app=QApplication(sys.argv); app.setLayoutDirection(Qt.RightToLeft); app.setStyleSheet(APP_STYLE)
    w=MainWindow(); w.show(); sys.exit(app.exec())
