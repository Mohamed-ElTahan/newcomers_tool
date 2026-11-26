import sys
from pathlib import Path
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.settings import COLUMNS


def export_to_excel(records: list, save_path: str):
    """
    تصدير قائمة السجلات إلى ملف Excel بتنسيق عربي RTL وخلايا مميزة للتحذيرات
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "بيانات المجندين"
    ws.sheet_view.rightToLeft = True

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    warn_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

    for c_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=c_idx, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(c_idx)].width = 20

    for r_idx, row_data in enumerate(records, start=2):
        for c_idx, col_name in enumerate(COLUMNS, start=1):
            val = row_data.get(col_name, "")
            clean_val = "" if col_name == "ملاحظات" else str(val)
            cell = ws.cell(row=r_idx, column=c_idx, value=clean_val)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if col_name == "الرقم القومي" and len(clean_val) != 14:
                cell.fill = warn_fill
            elif col_name == "تيلفون" and clean_val and not (
                len(clean_val) == 11 and clean_val.startswith(("010", "011", "012", "015"))
            ):
                cell.fill = warn_fill

    wb.save(save_path)
