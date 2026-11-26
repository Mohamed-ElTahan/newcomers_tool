import sys
from pathlib import Path
import datetime
import re
import customtkinter as ctk

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.settings import (
    COLUMNS, DISPLAY_COLUMNS_RTL, VALID_QUALIFICATIONS, VALID_RELIGIONS,
    VALID_MARITAL, VALID_EXTRA_YEAR, VALID_BLOOD_TYPES, EGYPT_GOVERNORATES
)
from src.utils.helpers import (
    rtl_ui, calculate_end_date, is_record_valid, extract_dob_from_national_id,
    extract_governorate_from_national_id, clean_and_validate_date, parse_date_safe,
    to_arabic_digits, to_english_digits, memory
)
from src.ui.components.date_picker import CTkDatePickerDialog
from src.ui.components.autocomplete import AutocompleteEntry


class RecordEditor(ctk.CTkFrame):
    """
    لوحة الإدخال السريع الذكية:
    - كتابة وحفظ وعرض الأرقام باللغة العربية
    - عداد الرقم القومي (X / 14)
    - اقتراحات تفاعلية للمهن والمراكز والقرى
    - قيود رقم الشرطة (5 أرقام) ورقم الهاتف (11 رقم)
    - تنسيق إجباري للرقم الثلاثي ( / / )
    - نظام التعلم التلقائي المستمر
    """
    DATE_FIELDS = {"تاريخ بداية التجنيد", "تاريخ نهاية التجنيد", "تاريخ الميلاد", "تاريخ الاستحقاق", "تاريخ الحضور"}

    def __init__(self, parent, on_save_callback=None, on_save_next_callback=None):
        super().__init__(parent)
        self.on_save_callback = on_save_callback
        self.on_save_next_callback = on_save_next_callback

        self.field_widgets = {}
        self.is_new_mode = False
        self.current_serial = None

        self._build_ui()

    def _build_ui(self):
        # 1. شريط التحكم العلوي داخل لوحة التعديل
        header_bar = ctk.CTkFrame(self, fg_color="transparent")
        header_bar.pack(fill="x", padx=12, pady=(6, 4))

        # عنوان الحالة
        self.edit_title_label = ctk.CTkLabel(
            header_bar,
            text=rtl_ui("إضافة سجل يدوي جديد"),
            font=("Arial", 15, "bold"),
            text_color="#60A5FA"
        )
        self.edit_title_label.pack(side="right", padx=6)

        # خيار تثبيت البيانات المشتركة للدفعة
        self.sticky_batch_var = ctk.BooleanVar(value=True)
        self.chk_sticky = ctk.CTkCheckBox(
            header_bar,
            text=rtl_ui("📌 تثبيت بيانات الدفعة (تاريخ التجنيد، المحافظة، المركز، الفئة)"),
            variable=self.sticky_batch_var,
            font=("Arial", 11, "bold"),
            checkbox_width=20,
            checkbox_height=20
        )
        self.chk_sticky.pack(side="right", padx=15)

        # أزرار الإجراءات السريعة
        self.btn_save_row = ctk.CTkButton(
            header_bar,
            text=rtl_ui("💾 حفظ السجل الحالي"),
            command=self._save_action,
            fg_color="#10B981",
            hover_color="#059669",
            width=140,
            height=32,
            font=("Arial", 12, "bold")
        )
        self.btn_save_row.pack(side="left", padx=4)

        self.btn_next_row = ctk.CTkButton(
            header_bar,
            text=rtl_ui("➕ حفظ وإضافة التالي (Enter)"),
            command=self._save_next_action,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            width=175,
            height=32,
            font=("Arial", 12, "bold")
        )
        self.btn_next_row.pack(side="left", padx=4)

        # 2. شبكة الحقول (موزعة على كامل العرض بـ 5 صفوف × 4 أعمدة)
        fields_grid = ctk.CTkFrame(self, fg_color="transparent")
        fields_grid.pack(fill="both", expand=True, padx=12, pady=4)

        editable_layout = [
            ["الاسم", "الرقم القومي", "رقم الشرطة", "الرقم الثلاثي"],
            ["المؤهل", "الديانة", "الحالة الاجتماعية", "سنة زيادة"],
            ["المحافطه","القرية", "المركز", "فصيله الدم"],
            ["المهنه", "تاريخ الحضور", "تاريخ بداية التجنيد", "تاريخ الاستحقاق"],
            ["تاريخ نهاية التجنيد", "تاريخ الميلاد", "تيلفون", "ملاحظات"],
        ]

        dropdown_options = {
            "المؤهل": VALID_QUALIFICATIONS,
            "الديانة": VALID_RELIGIONS,
            "الحالة الاجتماعية": VALID_MARITAL,
            "سنة زيادة": VALID_EXTRA_YEAR,
            "فصيله الدم": VALID_BLOOD_TYPES,
            "المحافطه": [""] + EGYPT_GOVERNORATES,
        }

        for r_i, row_fields in enumerate(editable_layout):
            for c_i, col_name in enumerate(row_fields):
                grid_col = 3 - c_i  # RTL order
                cell_box = ctk.CTkFrame(fields_grid, fg_color="transparent")
                cell_box.grid(row=r_i, column=grid_col, padx=5, pady=2, sticky="ew")
                fields_grid.grid_columnconfigure(grid_col, weight=1)

                # ترويسة الحقل مع الشارات التوضيحية
                lbl_bar = ctk.CTkFrame(cell_box, fg_color="transparent")
                lbl_bar.pack(fill="x")

                lbl = ctk.CTkLabel(lbl_bar, text=rtl_ui(col_name), font=("Arial", 11, "bold"), anchor="e")
                lbl.pack(side="right")

                # شارة العداد للرقم القومي (0 / 14)
                if col_name == "الرقم القومي":
                    self.nid_badge = ctk.CTkLabel(
                        lbl_bar, text="(٠ / ١٤)", font=("Arial", 10, "bold"), text_color="#EF4444"
                    )
                    self.nid_badge.pack(side="left", padx=4)
                elif col_name == "رقم الشرطة":
                    self.police_badge = ctk.CTkLabel(
                        lbl_bar, text="(٥ أو ٦ أرقام)", font=("Arial", 10), text_color="#9CA3AF"
                    )
                    self.police_badge.pack(side="left", padx=4)
                elif col_name == "تيلفون":
                    self.phone_badge = ctk.CTkLabel(
                        lbl_bar, text="(١١ رقم)", font=("Arial", 10), text_color="#9CA3AF"
                    )
                    self.phone_badge.pack(side="left", padx=4)

                # إنشاء الحقول المناسبة
                if col_name in dropdown_options:
                    widget = ctk.CTkComboBox(
                        cell_box,
                        values=dropdown_options[col_name],
                        justify="right",
                        height=28,
                        command=lambda val, fn=col_name: self._on_combo_changed(fn, val)
                    )
                    widget.set("")
                    widget.pack(fill="x")
                    self.field_widgets[col_name] = widget

                elif col_name in self.DATE_FIELDS:
                    # حاوية التاريخ وزر التقويم
                    input_container = ctk.CTkFrame(cell_box, fg_color="transparent")
                    input_container.pack(fill="x")

                    btn_cal = ctk.CTkButton(
                        input_container,
                        text="📅",
                        width=32,
                        height=28,
                        fg_color="#374151",
                        hover_color="#4B5563",
                        font=("Segoe UI Emoji", 12),
                        command=lambda fn=col_name: self._open_date_picker_for_field(fn)
                    )
                    btn_cal.pack(side="left", padx=(0, 2))

                    widget = ctk.CTkEntry(input_container, justify="right", height=28)
                    widget.pack(side="right", fill="x", expand=True)

                    widget.bind("<Double-Button-1>", lambda event, fn=col_name: self._open_date_picker_for_field(fn))

                    if col_name == "تاريخ الحضور":
                        today_ar = to_arabic_digits(datetime.date.today().strftime("%Y/%m/%d"))
                        widget.insert(0, today_ar)

                    self.field_widgets[col_name] = widget

                elif col_name == "المهنه":
                    # حقل إدخال ذكي مع اقتراحات المهن الشائعة والتعلم التلقائي
                    widget = AutocompleteEntry(
                        cell_box,
                        get_suggestions_func=lambda: memory.get_all_jobs(),
                        justify="right",
                        height=28
                    )
                    widget.pack(fill="x")
                    self.field_widgets[col_name] = widget

                elif col_name == "المركز":
                    # حقل إدخال ذكي مع اقتراحات مراكز المحافظة المختارة
                    widget = AutocompleteEntry(
                        cell_box,
                        get_suggestions_func=self._get_center_suggestions,
                        on_value_selected=self._on_center_selected,
                        justify="right",
                        height=28
                    )
                    widget.pack(fill="x")
                    self.field_widgets[col_name] = widget

                elif col_name == "القرية":
                    # حقل إدخال ذكي مع اقتراحات قرى المركز المختار والتعلم التلقائي
                    widget = AutocompleteEntry(
                        cell_box,
                        get_suggestions_func=self._get_village_suggestions,
                        justify="right",
                        height=28
                    )
                    widget.pack(fill="x")
                    self.field_widgets[col_name] = widget

                else:
                    widget = ctk.CTkEntry(cell_box, justify="right", height=28)
                    widget.pack(fill="x")
                    self.field_widgets[col_name] = widget

                # ربط مفتاح Enter للحفظ الفوري والتالي
                if isinstance(widget, (ctk.CTkEntry, AutocompleteEntry)):
                    widget.bind("<Return>", lambda event: self._save_next_action())

        # ربط القيود والتحويلات الذكية للأرقام العربية
        self._bind_smart_inputs()

    def _get_center_suggestions(self):
        gov = self.field_widgets["المحافطه"].get().strip()
        return memory.get_centers_for_gov(gov) if gov else []

    def _get_village_suggestions(self):
        center = self.field_widgets["المركز"].get().strip()
        return memory.get_villages_for_center(center) if center else []

    def _on_center_selected(self, center_val):
        # توجيه التركيز لخانة القرية بعد اختيار المركز
        village_w = self.field_widgets.get("القرية")
        if village_w:
            village_w.focus_set()

    def _bind_smart_inputs(self):
        """ربط الرقابة الذكية للحقول بالأرقام المشرقية والقيود"""
        # 1. الرقم القومي (14 رقم + أرقام عربية + عداد + استنتاج)
        nid_entry = self.field_widgets.get("الرقم القومي")
        if nid_entry:
            nid_entry.bind("<KeyRelease>", self._on_nid_typed)

        # 2. رقم الشرطة (5 أرقام كحد أقصى + أرقام عربية)
        police_entry = self.field_widgets.get("رقم الشرطة")
        if police_entry:
            police_entry.bind("<KeyRelease>", self._on_police_typed)

        # 3. الرقم الثلاثي (تنسيق إجباري / / )
        triple_entry = self.field_widgets.get("الرقم الثلاثي")
        if triple_entry:
            triple_entry.bind("<KeyRelease>", self._on_triple_typed)

        # 4. رقم الهاتف (11 رقم كحد أقصى + أرقام عربية)
        phone_entry = self.field_widgets.get("تيلفون")
        if phone_entry:
            phone_entry.bind("<KeyRelease>", self._on_phone_typed)

        # 5. تاريخ بداية التجنيد (أرقام عربية + حساب التواريخ)
        start_date_entry = self.field_widgets.get("تاريخ بداية التجنيد")
        if start_date_entry:
            start_date_entry.bind("<KeyRelease>", self._on_start_date_typed)

        # 6. ضبط اتجاه النص العربي لكافة حقول النصوص (الاسم، المهنة، القرية، المركز، ملاحظات)
        for field_name in ["الاسم", "المهنه", "القرية", "المركز", "ملاحظات"]:
            w = self.field_widgets.get(field_name)
            if w and isinstance(w, (ctk.CTkEntry, AutocompleteEntry)):
                # استخدام خط Windows عربي قياسي يدعم الـ Bidi الداخلي بشكل ممتاز
                w.configure(font=("Segoe UI", 12))
                w.bind("<KeyRelease>", lambda event, widget=w: self._ensure_arabic_typing(widget), add="+")

    def _ensure_arabic_typing(self, widget):
        """ضمان بقاء اتجاه النص العربي من اليمين لليسار أثناء الكتابة"""
        # حقول الإكمال التلقائي تتعامل مع النصوص بشكل مستقل
        if isinstance(widget, AutocompleteEntry):
            return

        val = widget.get()
        if val and not val.startswith("\u200F") and any("\u0600" <= c <= "\u06FF" for c in val):
            pos = widget.index("insert")
            widget.delete(0, "end")
            widget.insert(0, "\u200F" + val)
            widget.icursor(min(pos + 1, len(val) + 1))

    def _on_nid_typed(self, event=None):
        widget = self.field_widgets["الرقم القومي"]
        raw = to_english_digits(widget.get())
        digits = re.sub(r"\D", "", raw)[:14]  # 14 رقم كحد أقصى

        # تحويل فوري للأرقام العربية
        ar_digits = to_arabic_digits(digits)
        if widget.get() != ar_digits:
            pos = widget.index("insert")
            widget.delete(0, "end")
            widget.insert(0, ar_digits)
            widget.icursor(pos)

        # تحديث شارة العداد
        count = len(digits)
        count_ar = to_arabic_digits(str(count))
        if count == 14:
            self.nid_badge.configure(text=f"({count_ar} / ١٤) ✔", text_color="#10B981")
            # استنتاج تاريخ الميلاد والمحافظة
            dob = extract_dob_from_national_id(digits)
            if dob:
                self.field_widgets["تاريخ الميلاد"].delete(0, "end")
                self.field_widgets["تاريخ الميلاد"].insert(0, dob)

            gov = extract_governorate_from_national_id(digits)
            if gov and gov in EGYPT_GOVERNORATES:
                self.field_widgets["المحافطه"].set(gov)
        else:
            self.nid_badge.configure(text=f"({count_ar} / ١٤)", text_color="#EF4444")

    def _on_police_typed(self, event=None):
        widget = self.field_widgets["رقم الشرطة"]
        raw = to_english_digits(widget.get())
        digits = re.sub(r"\D", "", raw)[:6]  # السماح بـ 5 أو 6 أرقام كحد أقصى
        ar_digits = to_arabic_digits(digits)

        if widget.get() != ar_digits:
            pos = widget.index("insert")
            widget.delete(0, "end")
            widget.insert(0, ar_digits)
            widget.icursor(pos)

        if len(digits) in (5, 6):
            self.police_badge.configure(text=f"({to_arabic_digits(str(len(digits)))} أرقام) ✔", text_color="#10B981")
        else:
            self.police_badge.configure(text=f"({to_arabic_digits(str(len(digits)))} / ٦)", text_color="#F59E0B")

    def _on_triple_typed(self, event=None):
        """تنسيق الرقم الثلاثي تلقائياً وإلزام اتجاهه السليم LTR"""
        widget = self.field_widgets["الرقم الثلاثي"]
        text = widget.get().replace("\u200E", "").replace("\u200F", "").strip()

        # إبقاء الأرقام والـ /
        raw = to_english_digits(text)
        parts = [re.sub(r"\D", "", p) for p in raw.split("/") if p.strip()]

        if len(parts) == 3 and all(parts):
            # تنسيق الرقم الثلاثي مع علامة LRM لمنع محرك الخط من عكس الأطراف
            formatted = f"\u200E{to_arabic_digits(parts[0])} / {to_arabic_digits(parts[1])} / {to_arabic_digits(parts[2])}\u200E"
            if widget.get() != formatted and not text.endswith("/"):
                widget.delete(0, "end")
                widget.insert(0, formatted)

    def _on_phone_typed(self, event=None):
        widget = self.field_widgets["تيلفون"]
        raw = to_english_digits(widget.get())
        digits = re.sub(r"\D", "", raw)[:11]  # 11 رقم كحد أقصى
        ar_digits = to_arabic_digits(digits)

        if widget.get() != ar_digits:
            pos = widget.index("insert")
            widget.delete(0, "end")
            widget.insert(0, ar_digits)
            widget.icursor(pos)

        if len(digits) == 11 and digits.startswith(("010", "011", "012", "015")):
            self.phone_badge.configure(text="(١١ رقم) ✔", text_color="#10B981")
        else:
            self.phone_badge.configure(text=f"({to_arabic_digits(str(len(digits)))} / ١١)", text_color="#F59E0B")

    def _on_start_date_typed(self, event=None):
        widget = self.field_widgets["تاريخ بداية التجنيد"]
        text = widget.get().strip()
        # تحويل الأرقام لعربية
        ar_text = to_arabic_digits(text)
        if text != ar_text:
            pos = widget.index("insert")
            widget.delete(0, "end")
            widget.insert(0, ar_text)
            widget.icursor(pos)

        if len(to_english_digits(text)) >= 10:
            self._recalculate_military_dates(text)

    def _on_combo_changed(self, field_name: str, value: str):
        if field_name in {"المؤهل", "سنة زيادة"}:
            start_date = self.field_widgets["تاريخ بداية التجنيد"].get().strip()
            if start_date:
                self._recalculate_military_dates(start_date)

    def _recalculate_military_dates(self, start_date_str: str):
        qual = self.field_widgets["المؤهل"].get()
        extra = self.field_widgets["سنة زيادة"].get()
        calc_end = calculate_end_date(start_date_str, qual, extra)
        if calc_end:
            self.field_widgets["تاريخ نهاية التجنيد"].delete(0, "end")
            self.field_widgets["تاريخ نهاية التجنيد"].insert(0, calc_end)

            due_widget = self.field_widgets["تاريخ الاستحقاق"]
            if not due_widget.get().strip():
                due_widget.delete(0, "end")
                due_widget.insert(0, to_arabic_digits(start_date_str))

    def _open_date_picker_for_field(self, field_name: str):
        current_val = self.field_widgets[field_name].get().strip()
        parsed = parse_date_safe(current_val)

        def on_date_selected(date_str: str):
            widget = self.field_widgets[field_name]
            widget.delete(0, "end")
            ar_date = to_arabic_digits(date_str)
            widget.insert(0, ar_date)

            if field_name == "تاريخ بداية التجنيد":
                self._recalculate_military_dates(ar_date)

        CTkDatePickerDialog(
            parent=self.winfo_toplevel(),
            initial_date=parsed,
            on_select_callback=on_date_selected,
            title=f"اختر {field_name}"
        )

    def load_record(self, row_dict: dict):
        """تحميل بيانات سجل موجود لتعديله وعرضه بالأرقام العربية"""
        self.is_new_mode = False
        self.current_serial = to_arabic_digits(row_dict.get("م", ""))

        name = row_dict.get("الاسم", "")
        self.edit_title_label.configure(
            text=rtl_ui(f"تعديل بيانات السجل رقم {self.current_serial} - {name}"),
            text_color="#F59E0B"
        )
        self.btn_save_row.configure(text=rtl_ui("💾 حفظ التعديلات"), state="normal", fg_color="#D97706")
        self.btn_next_row.configure(state="normal")

        for col_name, widget in self.field_widgets.items():
            raw_val = "" if col_name == "ملاحظات" else str(row_dict.get(col_name, ""))
            raw_val = raw_val.replace("\u200F", "").strip()

            if col_name == "تاريخ الحضور" and not raw_val:
                val = to_arabic_digits(datetime.date.today().strftime("%Y/%m/%d"))
            else:
                val = to_arabic_digits(raw_val)

            if isinstance(widget, ctk.CTkComboBox):
                widget.set(val)
            else:
                widget.delete(0, "end")
                widget.insert(0, val)

        # تحديث الشارات
        self._on_nid_typed()
        self._on_police_typed()
        self._on_phone_typed()

    def set_new_record_mode(self, next_serial: int, preserve_sticky: bool = True):
        """تجهيز إدخال سجل يدوي جديد مع الحفاظ على بيانات الدفعة المشتركة"""
        self.is_new_mode = True
        self.current_serial = to_arabic_digits(str(next_serial))

        self.edit_title_label.configure(
            text=rtl_ui(f"إضافة سجل يدوي جديد (رقم: {self.current_serial})"),
            text_color="#60A5FA"
        )
        self.btn_save_row.configure(text=rtl_ui("💾 إضافة السجل"), state="normal", fg_color="#10B981")
        self.btn_next_row.configure(state="normal")

        sticky_fields = {
            "المؤهل", "الديانة", "الحالة الاجتماعية", "سنة زيادة",
            "المحافطه", "المركز", "تاريخ بداية التجنيد", "تاريخ نهاية التجنيد", "تاريخ الاستحقاق"
        }

        today_ar = to_arabic_digits(datetime.date.today().strftime("%Y/%m/%d"))

        for col_name, widget in self.field_widgets.items():
            if preserve_sticky and self.sticky_batch_var.get() and col_name in sticky_fields:
                continue

            if isinstance(widget, ctk.CTkComboBox):
                if col_name == "المؤهل":
                    widget.set("عالى")
                elif col_name == "الديانة":
                    widget.set("مسلم")
                elif col_name == "الحالة الاجتماعية":
                    widget.set("اعزب")
                elif col_name == "سنة زيادة":
                    widget.set("بدون")
                else:
                    widget.set("")
            else:
                widget.delete(0, "end")
                if col_name == "تاريخ الحضور":
                    widget.insert(0, today_ar)

        # إعادة تهيئة الشارات
        self._on_nid_typed()
        self._on_police_typed()
        self._on_phone_typed()

        # توجيه المؤشر إلى حقل الاسم مباشرة
        name_widget = self.field_widgets.get("الاسم")
        if name_widget:
            name_widget.focus_set()

    def get_current_values(self) -> dict:
        row_dict = {col: "" for col in COLUMNS}
        row_dict["م"] = to_arabic_digits(str(self.current_serial))
        row_dict["الفئة"] = "جندى"

        for col_name, widget in self.field_widgets.items():
            val = "" if col_name == "ملاحظات" else widget.get().strip()
            # إزالة علامة التوجيه الخفية قبل الحفظ في قاعدة البيانات
            val = val.replace("\u200F", "").strip()
            # حفظ كافة الأرقام بالأرقام العربية المشرقية
            row_dict[col_name] = to_arabic_digits(val)

        # استنتاج تاريخ الميلاد تلقائياً إن لم يكن مكتوباً
        if not row_dict.get("تاريخ الميلاد"):
            nid_dob = extract_dob_from_national_id(row_dict.get("الرقم القومي", ""))
            if nid_dob:
                row_dict["تاريخ الميلاد"] = nid_dob

        # حساب تاريخ نهاية التجنيد تلقائياً إن لم يكن محسوباً
        calc_end = calculate_end_date(
            row_dict.get("تاريخ بداية التجنيد", ""),
            row_dict.get("المؤهل", ""),
            row_dict.get("سنة زيادة", ""),
        )
        if calc_end:
            row_dict["تاريخ نهاية التجنيد"] = calc_end

        # تشغيل التعلم التلقائي وحفظ الإدخالات
        memory.learn_record(
            gov=row_dict.get("المحافطه", ""),
            center=row_dict.get("المركز", ""),
            village=row_dict.get("القرية", ""),
            job=row_dict.get("المهنه", "")
        )

        return row_dict

    def _save_action(self):
        if self.on_save_callback:
            data = self.get_current_values()
            self.on_save_callback(data, is_new=self.is_new_mode)

    def _save_next_action(self):
        if self.on_save_next_callback:
            data = self.get_current_values()
            self.on_save_next_callback(data, is_new=self.is_new_mode)
