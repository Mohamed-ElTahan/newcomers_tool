import tkinter as tk
import customtkinter as ctk


class AutocompletePopup(ctk.CTkToplevel):
    """
    نافذة منبثقة تفاعلية لعرض المقترحات بسلاسة أسفل حقل الإدخال
    """
    def __init__(self, entry_widget, suggestions_callback, on_select_callback):
        # استخدام toplevel الأب التابع للـ entry_widget لتفادي مشاكل النوافذ المستقلة
        super().__init__(entry_widget.winfo_toplevel())
        self.entry_widget = entry_widget
        self.suggestions_callback = suggestions_callback
        self.on_select_callback = on_select_callback

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.withdraw()

        self.listbox_frame = ctk.CTkFrame(self, corner_radius=6, border_width=1, border_color="#3B82F6", fg_color="#1E293B")
        self.listbox_frame.pack(fill="both", expand=True)

        self.listbox = tk.Listbox(
            self.listbox_frame,
            bg="#1E293B",
            fg="#F8FAFC",
            selectbackground="#2563EB",
            selectforeground="#FFFFFF",
            font=("Segoe UI", 11, "bold"),
            justify="right",
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            activestyle="none",
            exportselection=False
        )
        self.listbox.pack(side="left", fill="both", expand=True, padx=4, pady=4)

        # شريط تمرير إن كانت الاقتراحات كثيرة
        self.scrollbar = tk.Scrollbar(self.listbox_frame, orient="vertical", command=self.listbox.yview)
        self.scrollbar.pack(side="left", fill="y", pady=4)
        self.listbox.config(yscrollcommand=self.scrollbar.set)

        self.listbox.bind("<ButtonRelease-1>", self._on_item_clicked)
        self.listbox.bind("<Return>", self._on_item_clicked)

        # ربط أحداث الإدخال المباشر على Tkinter Entry الداخلي
        inner = getattr(self.entry_widget, "_entry", self.entry_widget)
        inner.bind("<FocusOut>", self._on_focus_out, add="+")
        inner.bind("<KeyRelease>", self._on_key_release, add="+")
        inner.bind("<Down>", self._on_down_key, add="+")
        inner.bind("<Up>", self._on_up_key, add="+")

    def _on_focus_out(self, event=None):
        self.after(200, self.hide)

    def _on_down_key(self, event=None):
        if self.state() != "withdrawn" and self.listbox.size() > 0:
            self.listbox.focus_set()
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(0)
            self.listbox.activate(0)
            return "break"

    def _on_up_key(self, event=None):
        if self.state() != "withdrawn" and self.listbox.size() > 0:
            self.listbox.focus_set()
            last_idx = self.listbox.size() - 1
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(last_idx)
            self.listbox.activate(last_idx)
            return "break"

    def _on_key_release(self, event=None):
        if event and event.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            if event.keysym == "Escape":
                self.hide()
            return

        raw_val = self.entry_widget.get()
        # تنظيف علامات التوجيه والمسافات
        typed_text = raw_val.replace("\u200F", "").replace("\u200E", "").strip()

        if not typed_text:
            self.hide()
            return

        all_suggestions = self.suggestions_callback()
        filtered = [s for s in all_suggestions if typed_text in s][:15]

        if not filtered:
            self.hide()
            return

        self.listbox.delete(0, tk.END)
        for item in filtered:
            self.listbox.insert(tk.END, item)

        self._position_popup(len(filtered))

    def _position_popup(self, count):
        self.update_idletasks()
        try:
            x = self.entry_widget.winfo_rootx()
            y = self.entry_widget.winfo_rooty() + self.entry_widget.winfo_height() + 2
            w = max(self.entry_widget.winfo_width(), 160)
            item_height = 24
            h = min(200, max(45, count * item_height + 12))
            self.geometry(f"{w}x{h}+{x}+{y}")
            self.deiconify()
            self.lift()
        except Exception:
            self.hide()

    def _on_item_clicked(self, event=None):
        sel = self.listbox.curselection()
        if sel:
            selected_val = self.listbox.get(sel[0])
            self.on_select_callback(selected_val)
        self.hide()
        self.entry_widget.focus_set()

    def hide(self):
        try:
            self.withdraw()
        except Exception:
            pass


class AutocompleteEntry(ctk.CTkEntry):
    """
    عنصر إدخال يدعم اقتراحات الإكمال التلقائي الذكي أثناء الكتابة
    """
    def __init__(self, master, get_suggestions_func, on_value_selected=None, **kwargs):
        super().__init__(master, **kwargs)
        self.get_suggestions_func = get_suggestions_func
        self.on_value_selected = on_value_selected
        self.popup = None

        # بناء القائمة المنبثقة بعد أن يصبح العنصر مرئياً ومحسوب الأبعاد
        self.after(200, self._init_popup)

    def _init_popup(self):
        if not self.popup:
            try:
                self.popup = AutocompletePopup(self, self.get_suggestions_func, self._apply_selection)
            except Exception:
                pass

    def _apply_selection(self, val):
        self.delete(0, "end")
        self.insert(0, val)
        if self.on_value_selected:
            self.on_value_selected(val)
