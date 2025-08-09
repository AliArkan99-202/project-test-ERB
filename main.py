import sys
import sqlite3
import csv
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QLabel, QMessageBox,
    QDialog, QFormLayout, QLineEdit, QComboBox, QDialogButtonBox, QTextEdit,
    QDateEdit, QFileDialog
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont, QColor, QPalette

from print_invoice import print_text


def ensure_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            receive_date TEXT,
            delivery_date TEXT,
            clothing_type TEXT,
            quantity INTEGER,
            status TEXT,
            amount TEXT,
            notes TEXT
        )
    """)
    conn.commit()
    conn.close()


class AddEditCustomerDialog(QDialog):
    def __init__(self, parent=None, data=None):
        super().__init__(parent)
        self.setWindowTitle("إضافة / تعديل بيانات الزبون")
        self.setFixedSize(400, 460)
        self.data = data
        self.init_ui()

    def init_ui(self):
        layout = QFormLayout()
        layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        layout.setFormAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)

        self.name_edit = QLineEdit()
        layout.addRow("اسم الزبون:", self.name_edit)

        self.phone_edit = QLineEdit()
        layout.addRow("رقم الهاتف:", self.phone_edit)

        self.receive_edit = QDateEdit()
        self.receive_edit.setCalendarPopup(True)
        self.receive_edit.setDisplayFormat("yyyy-MM-dd")
        self.receive_edit.setDate(QDate.currentDate())
        layout.addRow("تاريخ الاستلام:", self.receive_edit)

        self.delivery_edit = QDateEdit()
        self.delivery_edit.setCalendarPopup(True)
        self.delivery_edit.setDisplayFormat("yyyy-MM-dd")
        self.delivery_edit.setDate(QDate.currentDate())
        layout.addRow("تاريخ التسليم المتوقع:", self.delivery_edit)

        self.clothing_type_edit = QLineEdit()
        layout.addRow("نوع الملابس:", self.clothing_type_edit)

        self.quantity_edit = QLineEdit()
        layout.addRow("عدد القطع:", self.quantity_edit)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["قيد الغسل", "جاهز", "تم التسليم"])
        layout.addRow("الحالة:", self.status_combo)

        self.amount_edit = QLineEdit()
        layout.addRow("المبلغ المدفوع / الباقي:", self.amount_edit)

        self.notes_edit = QTextEdit()
        self.notes_edit.setFixedHeight(100)
        layout.addRow("ملاحظات:", self.notes_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)

        if self.data:
            self.name_edit.setText(self.data[1])
            self.phone_edit.setText(self.data[2])
            receive_date = QDate.fromString(self.data[3], "yyyy-MM-dd")
            if receive_date.isValid():
                self.receive_edit.setDate(receive_date)
            delivery_date = QDate.fromString(self.data[4], "yyyy-MM-dd")
            if delivery_date.isValid():
                self.delivery_edit.setDate(delivery_date)
            self.clothing_type_edit.setText(self.data[5])
            self.quantity_edit.setText(str(self.data[6]))
            status_index = self.status_combo.findText(self.data[7])
            if status_index >= 0:
                self.status_combo.setCurrentIndex(status_index)
            self.amount_edit.setText(self.data[8])
            self.notes_edit.setPlainText(self.data[9] if self.data[9] else "")

    def get_data(self):
        return [
            self.name_edit.text(),
            self.phone_edit.text(),
            self.receive_edit.date().toString("yyyy-MM-dd"),
            self.delivery_edit.date().toString("yyyy-MM-dd"),
            self.clothing_type_edit.text(),
            int(self.quantity_edit.text() or 0),
            self.status_combo.currentText(),
            self.amount_edit.text(),
            self.notes_edit.toPlainText()
        ]


class MainWindow(QWidget):
    def __init__(self):
        ensure_db()  # إضافة التأكد من وجود الجدول أو إنشائه
        super().__init__()
        self.setWindowTitle("المكوى الذهبي - الإصدار 1.1")
        self.setGeometry(150, 100, 1200, 680)
        self.data = []
        self.init_ui()
        self.load_data()

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        top_bar = QHBoxLayout()
        top_bar.setSpacing(15)

        self.btn_add = QPushButton("إضافة زبون جديد")
        self.btn_add.setFixedSize(180, 45)
        self.btn_add.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.btn_add.setStyleSheet("""
            QPushButton {
                background-color: #2e5c8a;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #1f3d5a;
            }
        """)
        self.btn_add.clicked.connect(self.add_customer)
        top_bar.addWidget(self.btn_add)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("ابحث عن اسم الزبون ...")
        self.search_edit.setFixedHeight(40)
        self.search_edit.setFont(QFont("Segoe UI", 12))
        self.search_edit.setStyleSheet("""
            QLineEdit {
                color: #000;
            }
            QLineEdit:placeholder {
                color: #888888;
                font-style: italic;
            }
        """)
        self.search_edit.textChanged.connect(self.search_customers)
        top_bar.addWidget(self.search_edit)

        self.btn_export = QPushButton("تصدير CSV")
        self.btn_export.setFixedSize(120, 45)
        self.btn_export.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.btn_export.setStyleSheet("""
            QPushButton {
                background-color: #4a4a4a;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #2d2d2d;
            }
        """)
        self.btn_export.clicked.connect(self.export_csv)
        top_bar.addWidget(self.btn_export)

        self.btn_about = QPushButton("عن البرنامج")
        self.btn_about.setFixedSize(120, 45)
        self.btn_about.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.btn_about.setStyleSheet("""
            QPushButton {
                background-color: #0078d7;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
        """)
        self.btn_about.clicked.connect(self.show_about_dialog)
        top_bar.addWidget(self.btn_about)

        main_layout.addLayout(top_bar)

        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "اسم الزبون", "رقم الهاتف", "تاريخ الاستلام", "تاريخ التسليم",
            "نوع الملابس", "عدد القطع", "الحالة", "المبلغ",
            "إجراءات", "ملاحظات"
        ])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(45)

        self.table.setColumnWidth(8, 300)
        self.table.setColumnWidth(9, 130)

        self.table.setStyleSheet("""
            QTableWidget {
                font-size: 12pt;
                gridline-color: #d0d0d0;
                background-color: #fafafa;
            }
            QHeaderView::section {
                background-color: #415a77;
                color: white;
                font-weight: bold;
                font-size: 13pt;
                height: 40px;
            }
            QTableWidget::item:selected {
                background-color: #a3cef1;
                color: black;
            }
        """)
        main_layout.addWidget(self.table)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(30)

        self.btn_refresh = QPushButton("تحديث البيانات")
        self.btn_refresh.setFixedSize(180, 45)
        self.btn_refresh.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.btn_refresh.setStyleSheet("""
            QPushButton {
                background-color: #2e5c8a;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #1f3d5a;
            }
        """)
        self.btn_refresh.clicked.connect(self.load_data)
        buttons_layout.addWidget(self.btn_refresh)

        main_layout.addLayout(buttons_layout)

        self.profit_label = QLabel("إجمالي الربح اليومي: 0")
        self.profit_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.profit_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.profit_label.setStyleSheet("color: #333;")
        main_layout.addWidget(self.profit_label)

        self.setLayout(main_layout)

        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#f0f2f5"))
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#e4e9f0"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.Button, QColor("#415a77"))
        palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#a3cef1"))
        palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
        QApplication.instance().setPalette(palette)

    def load_data(self):
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM customers")
        rows = cursor.fetchall()
        conn.close()

        self.data = rows
        self.display_data(self.data)

    def display_data(self, data_rows):
        self.table.setRowCount(len(data_rows))
        total_profit = 0

        for row, row_data in enumerate(data_rows):
            for col in range(9):
                self.table.setItem(row, col, QTableWidgetItem(str(row_data[col + 1])))

            btn_edit = QPushButton("تعديل")
            btn_edit.setFixedSize(85, 40)
            btn_edit.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            btn_edit.setStyleSheet(
                "background-color: none; color: black; border: 1.4px solid #415a77; border-radius: 7px;")
            btn_edit.clicked.connect(lambda checked, r=row_data[0]: self.edit_customer(r))

            btn_delete = QPushButton("حذف")
            btn_delete.setFixedSize(85, 40)
            btn_delete.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            btn_delete.setStyleSheet(
                "background-color: none; color: black; border: 1.4px solid #b00020; border-radius: 7px;")
            btn_delete.clicked.connect(lambda checked, r=row_data[0]: self.delete_customer(r))

            btn_print = QPushButton("طباعة")
            btn_print.setFixedSize(85, 40)
            btn_print.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            btn_print.setStyleSheet(
                "background-color: none; color: black; border: 1.4px solid #0078d7; border-radius: 7px;")
            btn_print.clicked.connect(lambda checked, r=row_data[0]: self.print_invoice(r))

            action_layout = QHBoxLayout()
            action_layout.setSpacing(8)
            action_layout.setContentsMargins(2, 2, 2, 2)
            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            action_layout.addWidget(btn_print)

            action_widget = QWidget()
            action_widget.setLayout(action_layout)

            self.table.setCellWidget(row, 8, action_widget)

            notes_preview = row_data[9] if row_data[9] else ""
            preview_text = (notes_preview[:18] + "...") if len(notes_preview) > 18 else notes_preview
            note_item = QTableWidgetItem(preview_text)
            note_item.setFont(QFont("Segoe UI", 11))
            self.table.setItem(row, 9, note_item)

            try:
                paid = int(row_data[8].split(" / ")[0])
                total_profit += paid
            except Exception:
                pass

        self.profit_label.setText(f"إجمالي الربح اليومي: {total_profit}")

    def search_customers(self, text):
        filtered = [row for row in self.data if text.strip() in row[1]]
        self.display_data(filtered)

    def add_customer(self):
        dialog = AddEditCustomerDialog(self)
        if dialog.exec():
            new_data = dialog.get_data()
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO customers
                (name, phone, receive_date, delivery_date, clothing_type, quantity, status, amount, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, new_data)
            conn.commit()
            conn.close()
            self.load_data()

    def edit_customer(self, customer_id):
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM customers WHERE id=?", (customer_id,))
        data = cursor.fetchone()
        conn.close()
        if not data:
            QMessageBox.warning(self, "خطأ", "الزبون غير موجود.")
            return

        dialog = AddEditCustomerDialog(self, data)
        if dialog.exec():
            new_data = dialog.get_data()
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE customers SET
                name=?, phone=?, receive_date=?, delivery_date=?, clothing_type=?, quantity=?, status=?, amount=?, notes=?
                WHERE id=?
            """, (*new_data, customer_id))
            conn.commit()
            conn.close()
            self.load_data()

    def delete_customer(self, customer_id):
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف هذا الزبون؟",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute("DELETE FROM customers WHERE id=?", (customer_id,))
            conn.commit()
            conn.close()
            self.load_data()

    def print_invoice(self, customer_id):
        reply = QMessageBox.question(self, "تأكيد الطباعة", "هل تريد طباعة الفاتورة؟",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("""
            SELECT name, phone, receive_date, delivery_date, clothing_type, quantity, status, amount FROM customers WHERE id=?
        """, (customer_id,))
        data = cursor.fetchone()
        conn.close()

        if data:
            name, phone, receive_date, delivery_date, clothing_type, quantity, status, amount = data
            clothes_details = f"  - {clothing_type} {quantity} قطعة"
            invoice_text = f"""
🧺 المكوى الذهبي
-----------------------
اسم الزبون: {name}
رقم الهاتف: {phone}

تاريخ الاستلام: {receive_date}
تاريخ التسليم: {delivery_date}

الملابس:
{clothes_details}

الحالة: {status}

المبلغ المدفوع / الباقي: {amount}

شكراً لثقتكم بنا!
"""
            print_text(invoice_text)
        else:
            QMessageBox.warning(self, "خطأ", "الزبون غير موجود للطباعة.")

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "حفظ ملف CSV", "", "CSV files (*.csv)")
        if path:
            try:
                with open(path, mode='w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    headers = [
                        "اسم الزبون", "رقم الهاتف", "تاريخ الاستلام", "تاريخ التسليم المتوقع",
                        "نوع الملابس", "عدد القطع", "الحالة", "المبلغ المدفوع / الباقي", "ملاحظات"
                    ]
                    writer.writerow(headers)
                    for row_data in self.data:
                        writer.writerow(row_data[1:])
                QMessageBox.information(self, "نجاح", "تم تصدير البيانات بنجاح.")
            except Exception as e:
                QMessageBox.warning(self, "خطأ", f"حدث خطأ أثناء التصدير:\n{str(e)}")

    def show_about_dialog(self):
        about_text = """
        🖥️ نظام إدارة المكوى الذهبي

        نسخة: 1.1
        تم التطوير من قبل: علي أركان
        تاريخ التطوير: 2025-08-08

        شكراً لاستخدامكم برنامجنا!
        """
        QMessageBox.information(self, "عن البرنامج", about_text.strip())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
