import sys
from pathlib import Path
import datetime
from tkinter import filedialog, messagebox
import customtkinter as ctk

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.settings import DISPLAY_COLUMNS_RTL, COLUMNS, DB_NAME
from src.utils.helpers import rtl_ui, is_record_valid
from src.utils.exporter import export_to_excel
from src.db.database import DatabaseManager
from src.ui.components.table import RecordsTable
from src.ui.components.editor import RecordEditor


class RecruitProApp(ctk.CTk):
    """
    النافذة الرئيسية لمنظومة إدخال سجلات المجندين اليدوية
    """
    def __init__(self):
        super().__init__()
        self.title("منظومة إدخال سجلات المجندين")
        self.after(10, lambda: self.state("zoomed"))

        # إدارة قاعدة بيانات SQLite
        self.db = DatabaseManager(DB_NAME)

        # المتغيرات العامة
        self.item_id_serial_map = {}
        self.serial_item_id_map = {}
        self.selected_item_id = None
        self.today_str = datetime.date.today().strftime("%Y/%m/%d")

        self._build_ui()
        self._load_existing_session_data()

        # إذا كانت قاعدة البيانات فارغة، تفعيل وضع الإدخال اليدوي فوراً
        if not self.table.get_all_item_ids():
            self.prepare_new_manual_record()

        # ربط اختصارات لوحة المفاتيح العامة
        self.bind("<F2>", lambda e: self.prepare_new_manual_record())
        self.bind("<Control-s>", lambda e: self.editor._save_action())
        self.bind("<Control-n>", lambda e: self.prepare_new_manual_record())
        self.bind("<Delete>", lambda e: self.confirm_delete_selected())

    def _build_ui(self):
        # 1. الشريط العلوي: أزرار التحكم السريعة والعداد
        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=12, pady=(8, 4))

        # زر إضافة سجل يدوي جديد
        self.btn_new_record = ctk.CTkButton(
            top, text="➕ إضافة سجل يدوي جديد (F2)",
            command=self.prepare_new_manual_record,
            width=180, height=34, fg_color="#2563EB", hover_color="#1D4ED8",
            font=("Arial", 12, "bold")
        )
        self.btn_new_record.pack(side="right", padx=6, pady=6)

        # زر حذف السجل المحدد
        self.btn_delete_record = ctk.CTkButton(
            top, text="❌ حذف السجل المحدد (Del)",
            command=self.confirm_delete_selected,
            width=170, height=34, fg_color="#DC2626", hover_color="#B91C1C",
            state="disabled", font=("Arial", 12, "bold")
        )
        self.btn_delete_record.pack(side="right", padx=4, pady=6)

        # زر تفريغ الجلسة بالكامل
        self.btn_clear_session = ctk.CTkButton(
            top, text="🗑️ مسح كل السجلات",
            command=self.confirm_clear_session,
            width=140, height=34, fg_color="#4B5563", hover_color="#374151",
            font=("Arial", 11, "bold")
        )
        self.btn_clear_session.pack(side="right", padx=4, pady=6)

        # زر تصدير Excel
        self.btn_export = ctk.CTkButton(
            top, text="📊 تصدير إلى Excel",
            command=self.export_excel,
            state="disabled", width=160, height=34, fg_color="#10B981", hover_color="#059669",
            font=("Arial", 12, "bold")
        )
        self.btn_export.pack(side="left", padx=6, pady=6)

        # شريط العداد الإحصائي وحالة الجلسة
        self.count_badge = ctk.CTkLabel(
            top, text="إجمالي السجلات: 0",
            font=("Arial", 13, "bold"), text_color="#60A5FA"
        )
        self.count_badge.pack(side="left", padx=15)

        self.status_label = ctk.CTkLabel(
            top, text="جاهز لإدخال السجلات",
            font=("Arial", 12)
        )
        self.status_label.pack(side="right", padx=15)

        # 2. القسم الأوسط: لوحة الإدخال والتعديل اليدوي (بكامل عرض الشاشة)
        self.editor = RecordEditor(
            self,
            on_save_callback=self.on_save_record,
            on_save_next_callback=self.on_save_and_next_record
        )
        self.editor.pack(fill="x", padx=12, pady=4)

        # 3. القسم السفلي: جدول الإكسل التفاعلي RTL
        self.table = RecordsTable(self, on_select_callback=self.on_table_row_selected)
        self.table.pack(fill="both", expand=True, padx=12, pady=(4, 10))

    def _update_count_badge(self):
        total = len(self.table.get_all_item_ids())
        self.count_badge.configure(text=f"إجمالي السجلات: {total}")
        if total > 0:
            self.btn_export.configure(state="normal")
        else:
            self.btn_export.configure(state="disabled")

    def _load_existing_session_data(self):
        """تحميل سجلات الجلسة السابقة من SQLite إن وجدت"""
        records = self.db.get_all_records()
        if not records:
            return

        for row in records:
            serial = int(row["م"])
            row_dict = {col: str(row.get(col, "") or "") for col in COLUMNS}

            values_rtl = [row_dict.get(col, "") for col in DISPLAY_COLUMNS_RTL]
            tag = "ok_row" if is_record_valid(row_dict) else "needs_review"
            item_id = self.table.insert_row(values_rtl, tag=tag)

            self.item_id_serial_map[item_id] = serial
            self.serial_item_id_map[serial] = item_id

        self._update_count_badge()
        self.status_label.configure(text=f"تم استعادة {len(records)} سجل من الجلسة السابقة.")

        all_items = self.table.get_all_item_ids()
        if all_items:
            self.table.select_row(all_items[-1])

    def prepare_new_manual_record(self):
        """تجهيز إدخال سجل جديد يدوياً في لوحة التعديل"""
        next_serial = self.db.get_max_serial() + 1
        self.selected_item_id = None
        self.btn_delete_record.configure(state="disabled")
        self.editor.set_new_record_mode(next_serial, preserve_sticky=True)
        self.status_label.configure(text=f"جاهز لإدخال السجل رقم {next_serial}")

    def on_table_row_selected(self, item_id: str):
        self.selected_item_id = item_id
        vals_rtl = self.table.get_row_values(item_id)
        row_dict = dict(zip(DISPLAY_COLUMNS_RTL, vals_rtl))
        self.editor.load_record(row_dict)
        self.btn_delete_record.configure(state="normal")

    def on_save_record(self, row_dict: dict, is_new: bool = False):
        serial = int(row_dict.get("م", 0))
        tag = "ok_row" if is_record_valid(row_dict) else "needs_review"
        values_rtl = [row_dict.get(col, "") for col in DISPLAY_COLUMNS_RTL]

        if is_new:
            # إضافة سجل جديد
            new_serial = self.db.insert_record(row_dict)
            row_dict["م"] = str(new_serial)
            values_rtl = [row_dict.get(col, "") for col in DISPLAY_COLUMNS_RTL]

            item_id = self.table.insert_row(values_rtl, tag=tag)
            self.item_id_serial_map[item_id] = new_serial
            self.serial_item_id_map[new_serial] = item_id

            self.selected_item_id = item_id
            self.table.select_row(item_id)
            self.status_label.configure(text=f"تمت إضافة السجل رقم {new_serial} بنجاح ✅")
        else:
            # تعديل سجل قائم
            if not self.selected_item_id:
                return
            self.db.update_record(serial, row_dict)
            self.table.update_row(self.selected_item_id, values_rtl, tag=tag)
            self.status_label.configure(text=f"تم حفظ تعديلات السجل رقم {serial} ✅")

        self._update_count_badge()

    def on_save_and_next_record(self, row_dict: dict, is_new: bool = False):
        """حفظ السجل الحالي وتجهيز السجل التالي مباشرة للعمل السريع"""
        self.on_save_record(row_dict, is_new=is_new)
        self.prepare_new_manual_record()

    def confirm_delete_selected(self):
        """حذف السجل المحدد حالياً بعد التأكيد"""
        if not self.selected_item_id:
            return
        serial = self.item_id_serial_map.get(self.selected_item_id)
        if not serial:
            return

        ans = messagebox.askyesno(
            "تأكيد الحذف",
            f"هل أنت متأكد من رغبتك في حذف السجل رقم {serial}؟"
        )
        if ans:
            self.db.delete_record(serial)
            # حذف من الجدول
            self.table.tree.delete(self.selected_item_id)
            if self.selected_item_id in self.item_id_serial_map:
                del self.item_id_serial_map[self.selected_item_id]
            if serial in self.serial_item_id_map:
                del self.serial_item_id_map[serial]

            self.selected_item_id = None
            self.btn_delete_record.configure(state="disabled")
            self._update_count_badge()
            self.prepare_new_manual_record()
            self.status_label.configure(text=f"تم حذف السجل رقم {serial} بنجاح.")

    def confirm_clear_session(self):
        """تأكيد تفريغ بيانات الجلسة"""
        ans = messagebox.askyesno(
            "مسح كل السجلات",
            "هل أنت متأكد من مسح جميع السجلات الحالية والبدء من جديد؟\nلا يمكن التراجع عن هذه الخطوة."
        )
        if ans:
            self.db.clear_session()
            self.table.clear()
            self.item_id_serial_map.clear()
            self.serial_item_id_map.clear()
            self.selected_item_id = None
            self.btn_delete_record.configure(state="disabled")
            self._update_count_badge()
            self.prepare_new_manual_record()
            self.status_label.configure(text="تم مسح جميع السجلات.")

    def export_excel(self):
        """تصدير السجلات إلى ملف Excel بتنسيق RTL مع تسمية افتراضية: السجلات-التاريخ-الوقت"""
        records = self.db.get_all_records()
        if not records:
            messagebox.showwarning("تنبيه", "لا توجد سجلات لتصديرها!")
            return

        # توليد الاسم الافتراضي: السجلات-YYYY-MM-DD-HH-MM
        now_str = datetime.datetime.now().strftime("%Y-%m-%d-%H-%M")
        default_filename = f"السجلات-{now_str}.xlsx"

        save_path = filedialog.asksaveasfilename(
            initialfile=default_filename,
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx")],
            title="حفظ ملف الإكسل"
        )
        if not save_path:
            return

        export_to_excel(records, save_path)
        messagebox.showinfo("تم بنجاح", f"تم حفظ ملف الإكسل بنجاح بنسق عربي سليم:\n{save_path}")
