import customtkinter as ctk
from src.ui.app import RecruitProApp


def main():
    # ضبط مظهر CustomTkinter
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")

    # تشغيل التطبيق
    app = RecruitProApp()
    app.mainloop()


if __name__ == "__main__":
    main()
