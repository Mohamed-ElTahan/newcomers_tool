import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.settings import DISPLAY_COLUMNS_RTL


class RecordsTable(ctk.CTkFrame):
    """
    مكون الجدول التفاعلي لعرض السجلات باتجاه RTL وشريط تمرير أفقي ورأسي.
    يبدأ شريط التمرير الأفقي من اليمين (نهاية الجدول اليميني).
    """
    def __init__(self, parent, on_select_callback=None):
        super().__init__(parent)
        self.on_select_callback = on_select_callback

        self._configure_modern_style()

        self.sy = ttk.Scrollbar(self, orient="vertical")
        self.sx = ttk.Scrollbar(self, orient="horizontal")

        self.tree = ttk.Treeview(
            self,
            columns=DISPLAY_COLUMNS_RTL,
            show="headings",
            yscrollcommand=self.sy.set,
            xscrollcommand=self.sx.set,
            style="Military.Treeview"
        )
        self.sy.config(command=self.tree.yview)
        self.sx.config(command=self._on_sx_scroll)

        # تخصيص عرض دقيق لكل عمود يتناسب مع محتواه
        column_widths = {
            "م": 55,
            "الاسم": 190,
            "الرقم القومي": 140,
            "رقم الشرطة": 90,
            "الرقم الثلاثي": 130,
            "الفئة": 75,
            "المؤهل": 95,
            "الديانة": 75,
            "الحالة الاجتماعية": 115,
            "سنة زيادة": 85,
            "تاريخ بداية التجنيد": 125,
            "تاريخ نهاية التجنيد": 125,
            "المهنه": 140,
            "تاريخ الاستحقاق": 115,
            "القرية": 120,
            "المركز": 110,
            "المحافطه": 100,
            "تاريخ الميلاد": 110,
            "تاريخ الحضور": 110,
            "فصيله الدم": 100,
            "تيلفون": 115,
            "ملاحظات": 150,
        }

        for col in DISPLAY_COLUMNS_RTL:
            self.tree.heading(col, text=col)
            align = "e" if col in ("الاسم","ملاحظات") else "center"
            width = column_widths.get(col, 120)
            self.tree.column(col, width=width, minwidth=width-20, anchor=align)

        # تلوين الصفوف بالتناوب (Zebra Striping)
        self.tree.tag_configure("row_even", background="#1E293B", foreground="#F8FAFC")
        self.tree.tag_configure("row_odd", background="#0F172A", foreground="#F8FAFC")
        self.tree.tag_configure("needs_review", background="#78350F", foreground="#FEF3C7")

        self.sy.pack(side="left", fill="y")
        self.sx.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # ضبط بداية العرض إلى أقصى اليمين
        self.after(100, self.scroll_to_right)

    def _configure_modern_style(self):
        """تطبيق ستايل داكن حديث واحترافي على جدول السجلات"""
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # تصميم الترويسة (Header)
        style.configure(
            "Military.Treeview.Heading",
            background="#1E3A8A",          # كحلي عسكري فخم
            foreground="#FFFFFF",          # أبيض ناصع
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padding=(4, 8)
        )
        style.map(
            "Military.Treeview.Heading",
            background=[("active", "#1D4ED8")]
        )

        # تصميم خلايا الجدول (Rows)
        style.configure(
            "Military.Treeview",
            background="#0F172A",          # خلفية داكنة فخمة
            foreground="#F8FAFC",          # خط أبيض مريح
            fieldbackground="#0F172A",
            rowheight=32,                  # ارتفاع مريح جداً للقراءة والضغط
            font=("Segoe UI", 11),         # خط واضح وأنيق يدعم العربية
            relief="flat",
            borderwidth=0
        )
        # لون الصف المحدد
        style.map(
            "Military.Treeview",
            background=[("selected", "#2563EB")],  # أزرق بارز ومميز عند التحديد
            foreground=[("selected", "#FFFFFF")]
        )

    def _on_sx_scroll(self, *args):
        self.tree.xview(*args)

    def scroll_to_right(self):
        """تحريك عرض الجدول ليكون في البداية من أقصى اليمين (RTL)"""
        self.tree.xview_moveto(1.0)

    def _on_tree_select(self, event=None):
        if self.on_select_callback:
            sel = self.tree.selection()
            if sel:
                self.on_select_callback(sel[0])

    def _format_cell_for_display(self, col_name: str, val) -> str:
        s_val = str(val) if val is not None else ""
        if not s_val:
            return ""

        # الرقم الثلاثي: يتم فك مقاطعه وإحاطتها بـ LTR Isolate لمنع انعكاس المائلات والأرقام
        if col_name == "الرقم الثلاثي":
            parts = [p.strip() for p in s_val.replace("\u200F", "").replace("\u200E", "").split("/") if p.strip()]
            if len(parts) == 3:
                return f"\u200E{parts[0]} / {parts[1]} / {parts[2]}\u200E"
            return f"\u200E{s_val}\u200E"

        # النصوص العربية (الاسم، المهنة، المركز، إلخ): إضافة RLM لترتيب الكلمات العربي الصحيح
        if any("\u0600" <= c <= "\u06FF" for c in s_val):
            return "\u200F" + s_val.replace("\u200F", "")

        return s_val

    def insert_row(self, row_values_rtl: list, tag: str = "ok_row") -> str:
        formatted_vals = []
        for col_name, val in zip(DISPLAY_COLUMNS_RTL, row_values_rtl):
            formatted_vals.append(self._format_cell_for_display(col_name, val))

        current_count = len(self.tree.get_children())
        if tag == "ok_row":
            row_tag = "row_even" if current_count % 2 == 0 else "row_odd"
        else:
            row_tag = "needs_review"

        item_id = self.tree.insert("", "end", values=formatted_vals, tags=(row_tag,))
        return item_id

    def update_row(self, item_id: str, row_values_rtl: list, tag: str = "ok_row"):
        formatted_vals = []
        for col_name, val in zip(DISPLAY_COLUMNS_RTL, row_values_rtl):
            formatted_vals.append(self._format_cell_for_display(col_name, val))

        if tag == "ok_row":
            idx = self.tree.index(item_id)
            row_tag = "row_even" if idx % 2 == 0 else "row_odd"
        else:
            row_tag = "needs_review"

        self.tree.item(item_id, values=formatted_vals, tags=(row_tag,))

    def get_row_values(self, item_id: str) -> list:
        raw_vals = list(self.tree.item(item_id, "values"))
        return [str(v).replace("\u200F", "").replace("\u200E", "").strip() for v in raw_vals]

    def get_all_item_ids(self) -> list:
        return list(self.tree.get_children())

    def clear(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def select_row(self, item_id: str):
        if item_id:
            self.tree.selection_set(item_id)
            self.tree.focus(item_id)
            self.tree.see(item_id)

    def get_selected(self) -> str:
        sel = self.tree.selection()
        return sel[0] if sel else None

    def get_next(self, item_id: str) -> str:
        return self.tree.next(item_id)
