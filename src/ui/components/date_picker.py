import sys
from pathlib import Path
import calendar
import datetime
import customtkinter as ctk

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.utils.helpers import rtl_ui, normalize_digits


class CTkDatePickerDialog(ctk.CTkToplevel):
    """
    نافذة منبثقة تفاعلية لاختيار التاريخ متناسقة مع CustomTkinter
    تدعم التنقل بين الأشهر والسنوات، واختيار سريع للسنة والشهر، وتحديد اليوم
    """
    ARABIC_MONTHS = [
        "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
        "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"
    ]
    WEEK_DAYS = ["سبت", "أحد", "اثنين", "ثلاثاء", "أربعاء", "خميس", "جمعة"]

    def __init__(self, parent, initial_date=None, on_select_callback=None, title="اختر التاريخ"):
        super().__init__(parent)
        self.title(rtl_ui(title))
        self.geometry("340x380")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.transient(parent)
        self.grab_set()

        self.on_select = on_select_callback

        # التاريخ الحالي أو الممرر
        if initial_date and isinstance(initial_date, (datetime.date, datetime.datetime)):
            self.current_year = initial_date.year
            self.current_month = initial_date.month
            self.selected_day = initial_date.day
        else:
            today = datetime.date.today()
            self.current_year = today.year
            self.current_month = today.month
            self.selected_day = today.day

        self._build_ui()
        self._populate_calendar()

        # جعل النافذة تتركز في منتصف الشاشة / الأب
        self.after(50, self._center_window)

    def _center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self):
        # 1. شريط التحكم في السنة والشهر
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=(10, 5))

        self.btn_prev = ctk.CTkButton(
            header_frame, text="<", width=35, height=28, command=self._prev_month
        )
        self.btn_prev.pack(side="left", padx=2)

        # قائمة الشهور
        self.combo_month = ctk.CTkComboBox(
            header_frame,
            values=self.ARABIC_MONTHS,
            width=110,
            height=28,
            justify="center",
            command=self._on_month_changed
        )
        self.combo_month.set(self.ARABIC_MONTHS[self.current_month - 1])
        self.combo_month.pack(side="left", padx=3)

        # قائمة السنين (من 1950 إلى 2040)
        years = [str(y) for y in range(1950, 2041)]
        self.combo_year = ctk.CTkComboBox(
            header_frame,
            values=years,
            width=85,
            height=28,
            justify="center",
            command=self._on_year_changed
        )
        self.combo_year.set(str(self.current_year))
        self.combo_year.pack(side="left", padx=3)

        self.btn_next = ctk.CTkButton(
            header_frame, text=">", width=35, height=28, command=self._next_month
        )
        self.btn_next.pack(side="right", padx=2)

        # 2. عناوين أيام الأسبوع
        days_header = ctk.CTkFrame(self, fg_color="transparent")
        days_header.pack(fill="x", padx=10, pady=(4, 2))

        # في مصر والعالم العربي: يبدأ الأسبوع السبت (5 في تقويم بايثون)
        for i, day_name in enumerate(self.WEEK_DAYS):
            lbl = ctk.CTkLabel(
                days_header, text=rtl_ui(day_name), font=("Arial", 11, "bold"), text_color="#90CAF9"
            )
            days_header.grid_columnconfigure(6 - i, weight=1)
            lbl.grid(row=0, column=6 - i, sticky="ew")

        # 3. شبكة أيام الشهر
        self.cal_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cal_frame.pack(fill="both", expand=True, padx=10, pady=4)
        for col in range(7):
            self.cal_frame.grid_columnconfigure(col, weight=1)

        # 4. زر اليوم وزر الإلغاء
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="x", padx=10, pady=(2, 10))

        btn_today = ctk.CTkButton(
            bottom_frame, text=rtl_ui("اليوم"), width=80, height=28, command=self._select_today
        )
        btn_today.pack(side="right", padx=5)

        btn_cancel = ctk.CTkButton(
            bottom_frame, text=rtl_ui("إلغاء"), width=80, height=28, fg_color="#555555", hover_color="#444444", command=self.destroy
        )
        btn_cancel.pack(side="left", padx=5)

    def _populate_calendar(self):
        for widget in self.cal_frame.winfo_children():
            widget.destroy()

        cal = calendar.Calendar(firstweekday=5)  # 5 = Saturday
        month_days = cal.monthdayscalendar(self.current_year, self.current_month)

        today = datetime.date.today()

        for r_idx, week in enumerate(month_days):
            for c_idx, day in enumerate(week):
                grid_c = 6 - c_idx  # RTL grid
                if day == 0:
                    lbl_empty = ctk.CTkLabel(self.cal_frame, text="", height=28)
                    lbl_empty.grid(row=r_idx, column=grid_c, padx=1, pady=1, sticky="nsew")
                else:
                    is_today = (self.current_year == today.year and self.current_month == today.month and day == today.day)
                    is_selected = (day == self.selected_day)

                    fg = "#1f6aa5" if is_selected else ("#2e7d32" if is_today else "transparent")
                    hover = "#144870" if is_selected else "#333333"

                    btn = ctk.CTkButton(
                        self.cal_frame,
                        text=str(day),
                        width=32,
                        height=28,
                        fg_color=fg,
                        hover_color=hover,
                        font=("Arial", 12, "bold" if (is_selected or is_today) else "normal"),
                        command=lambda d=day: self._on_day_clicked(d)
                    )
                    btn.grid(row=r_idx, column=grid_c, padx=1, pady=1, sticky="nsew")

    def _prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self._update_combos()
        self._populate_calendar()

    def _next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self._update_combos()
        self._populate_calendar()

    def _on_month_changed(self, choice):
        if choice in self.ARABIC_MONTHS:
            self.current_month = self.ARABIC_MONTHS.index(choice) + 1
            self._populate_calendar()

    def _on_year_changed(self, choice):
        try:
            self.current_year = int(choice)
            self._populate_calendar()
        except ValueError:
            pass

    def _update_combos(self):
        self.combo_month.set(self.ARABIC_MONTHS[self.current_month - 1])
        self.combo_year.set(str(self.current_year))

    def _select_today(self):
        today = datetime.date.today()
        self.current_year = today.year
        self.current_month = today.month
        self._on_day_clicked(today.day)

    def _on_day_clicked(self, day: int):
        formatted = f"{self.current_year:04d}/{self.current_month:02d}/{day:02d}"
        if self.on_select:
            self.on_select(formatted)
        self.destroy()
