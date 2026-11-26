import sys
from pathlib import Path
import re
import datetime
import json
import os

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.settings import (
    EGYPT_GOVERNORATES, VALID_BLOOD_TYPES, VALID_QUALIFICATIONS,
    VALID_RELIGIONS, VALID_MARITAL, VALID_EXTRA_YEAR, NID_GOVERNORATE_CODES,
    GOVERNORATE_CENTERS, COMMON_JOBS, LEARNING_MEMORY_FILE
)

# جداول التحويل بين الأرقام الإنجليزية والأرقام المشرقية العربية
ENG_TO_AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
AR_TO_ENG_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def to_arabic_digits(text: str) -> str:
    """تحويل أي أرقام إنجليزية في النص إلى أرقام عربية مشرقية (٠١٢٣٤٥٦٧٨٩)"""
    if text is None:
        return ""
    return str(text).translate(ENG_TO_AR_DIGITS)


def to_english_digits(text: str) -> str:
    """تحويل الأرقام المشرقية إلى إنجليزية للحسابات والتواريخ البرمجية"""
    if text is None:
        return ""
    return str(text).translate(AR_TO_ENG_DIGITS).strip()


def rtl_ui(text: str) -> str:
    if not text:
        return ""
    return str(text).strip()


def normalize_digits(text: str) -> str:
    return to_english_digits(text)


def parse_date_safe(date_str: str):
    """تحليل نص التاريخ من أرقام عربية أو إنجليزية"""
    if not date_str:
        return None
    cleaned = to_english_digits(str(date_str)).replace("-", "/").replace(".", "/").strip()
    parts = [p.strip() for p in cleaned.split("/") if p.strip()]
    if len(parts) == 3:
        try:
            if len(parts[0]) == 4:
                y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
            else:
                d, m, y = int(parts[0]), int(parts[1]), int(parts[2])
            if 1900 <= y <= 2100 and 1 <= m <= 12 and 1 <= d <= 31:
                return datetime.date(y, m, d)
            return None
        except ValueError:
            return None
    return None


def clean_and_validate_date(raw_text: str) -> str:
    txt = to_english_digits(raw_text)
    m = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", txt)
    if m:
        candidate = f"{m.group(1)}/{m.group(2).zfill(2)}/{m.group(3).zfill(2)}"
        if parse_date_safe(candidate):
            return to_arabic_digits(candidate)
    digits = re.sub(r"\D", "", txt)
    if len(digits) == 8:
        candidate = f"{digits[:4]}/{digits[4:6]}/{digits[6:8]}"
        if parse_date_safe(candidate):
            return to_arabic_digits(candidate)
    return ""


def extract_dob_from_national_id(nid: str) -> str:
    """استخراج تاريخ الميلاد بصيغة أرقام عربية (YYYY/MM/DD) من الرقم القومي"""
    nid = to_english_digits(str(nid))
    if len(nid) != 14 or not nid.isdigit():
        return ""
    century = nid[0]
    if century == "2":
        year = 1900 + int(nid[1:3])
    elif century == "3":
        year = 2000 + int(nid[1:3])
    else:
        return ""
    month = int(nid[3:5])
    day = int(nid[5:7])
    try:
        dt = datetime.date(year, month, day)
        eng_date = dt.strftime("%Y/%m/%d")
        return to_arabic_digits(eng_date)
    except ValueError:
        return ""


def extract_governorate_from_national_id(nid: str) -> str:
    """استنتاج المحافظة من كود الرقم القومي (الخانة 8 و 9)"""
    nid = to_english_digits(str(nid))
    if len(nid) >= 9 and nid.isdigit():
        gov_code = nid[7:9]
        return NID_GOVERNORATE_CODES.get(gov_code, "")
    return ""


def add_months(start_date: datetime.date, months: int) -> datetime.date:
    year = start_date.year + (start_date.month - 1 + months) // 12
    month = (start_date.month - 1 + months) % 12 + 1
    next_month_first = datetime.date(year + (month // 12), (month % 12) + 1, 1)
    last_day = (next_month_first - datetime.timedelta(days=1)).day
    day = min(start_date.day, last_day)
    return datetime.date(year, month, day)


# جدول مواعيد نهاية الخدمة المعتمدة لدى السجلات العسكرية (بناءً على الدفعة والمؤهل وسنة الزيادة)
MILITARY_SCHEDULE = {
    # دفعة شهر 1
    1: {
        "بدون": {
            "عالى": (1, 2, 28),         # سنة: 2-28
            "فوق متوسط": (1, 8, 30),    # سنة ونصف: 8-30
            "متوسط": (2, 2, 28),        # سنتين: 2-28
            "امى": (3, 2, 28),          # 3 سنوات: 2-28
        },
        "سنه زيادة": {
            "عالى": (1, 4, 30),         # + شهرين: 4-30
            "فوق متوسط": (1, 10, 30),   # + شهرين: 10-30
            "متوسط": (2, 4, 30),        # + شهرين: 4-30
            "امى": (3, 4, 30),          # + شهرين: 4-30
        }
    },
    # دفعة شهر 4
    4: {
        "بدون": {
            "عالى": (1, 5, 30),         # سنة: 5-30
            "فوق متوسط": (1, 11, 30),   # سنة ونصف: 11-30
            "متوسط": (2, 5, 30),        # سنتين: 5-30
            "امى": (3, 5, 30),          # 3 سنوات: 5-30
        },
        "سنه زيادة": {
            "عالى": (1, 7, 30),         # + شهرين: 7-30
            "فوق متوسط": (2, 1, 30),    # + شهرين: 1-30 العام بعد القادم
            "متوسط": (2, 7, 30),        # + شهرين: 7-30
            "امى": (3, 7, 30),          # + شهرين: 7-30
        }
    },
    # دفعة شهر 7
    7: {
        "بدون": {
            "عالى": (1, 8, 30),         # سنة: 8-30
            "فوق متوسط": (2, 2, 28),    # سنة ونصف: 2-28 العام بعد القادم
            "متوسط": (2, 8, 30),        # سنتين: 8-30
            "امى": (3, 8, 30),          # 3 سنوات: 8-30
        },
        "سنه زيادة": {
            "عالى": (1, 10, 30),        # + شهرين: 10-30
            "فوق متوسط": (2, 4, 30),    # + شهرين: 4-30
            "متوسط": (2, 10, 30),       # + شهرين: 10-30
            "امى": (3, 10, 30),         # + شهرين: 10-30
        }
    },
    # دفعة شهر 10
    10: {
        "بدون": {
            "عالى": (1, 11, 30),        # سنة: 11-30
            "فوق متوسط": (2, 5, 30),    # سنة ونصف: 5-30 العام بعد القادم
            "متوسط": (2, 11, 30),       # سنتين: 11-30
            "امى": (3, 11, 30),         # 3 سنوات: 11-30
        },
        "سنه زيادة": {
            "عالى": (2, 1, 30),         # + شهرين: 1-30
            "فوق متوسط": (2, 7, 30),    # + شهرين: 7-30
            "متوسط": (3, 1, 30),        # + شهرين: 1-30
            "امى": (3, 1, 30),          # + شهرين: 1-30
        }
    }
}


def calculate_end_date(start_str: str, qualification: str, extra_year: str) -> str:
    """
    حساب تاريخ نهاية التجنيد الرسمي بدقة مطابقة لجدول تعليمات السجلات العسكرية المصرية
    بناءً على شهر الدفعة (1، 4، 7، 10) والمؤهل وسنة الزيادة (شهرين)
    """
    start_dt = parse_date_safe(start_str)
    if not start_dt:
        return ""

    # تحديد أقرب دفعة من دفعات التجنيد الأربعة (1، 4، 7، 10)
    batch_month = start_dt.month
    if batch_month not in MILITARY_SCHEDULE:
        batch_month = min([1, 4, 7, 10], key=lambda m: abs(m - start_dt.month))

    is_extra = "سنه زيادة" if extra_year == "سنه زيادة" else "بدون"
    qual = qualification if qualification in ["عالى", "فوق متوسط", "متوسط", "امى"] else "عالى"

    years_add, target_month, target_day = MILITARY_SCHEDULE[batch_month][is_extra][qual]
    target_year = start_dt.year + years_add

    # مراعاة السنة الكبيسة لشهر فبراير (29 بدلاً من 28)
    if target_month == 2 and target_day == 28:
        import calendar
        if calendar.isleap(target_year):
            target_day = 29

    end_str = f"{target_year:04d}/{target_month:02d}/{target_day:02d}"
    return to_arabic_digits(end_str)


def is_record_valid(data: dict) -> bool:
    """فحص سلامة وصحة بيانات السجل"""
    nid = to_english_digits(str(data.get("الرقم القومي", "")))
    if len(nid) != 14 or not nid.isdigit() or nid[0] not in {"2", "3"}:
        return False

    police = to_english_digits(str(data.get("رقم الشرطة", "")))
    if len(police) not in (5, 6) or not police.isdigit():
        return False

    phone = to_english_digits(str(data.get("تيلفون", "")))
    if phone and not (len(phone) == 11 and phone.startswith(("010", "011", "012", "015"))):
        return False

    triple_parts = [p for p in to_english_digits(str(data.get("الرقم الثلاثي", ""))).split("/") if p.isdigit()]
    if len(triple_parts) != 3:
        return False

    for req in ["الاسم", "رقم الشرطة", "تاريخ بداية التجنيد", "تاريخ نهاية التجنيد", "فصيله الدم", "المحافطه"]:
        if not data.get(req, ""):
            return False

    return True


# ========================================================
# نظام التعلم التلقائي وتخزين الإدخالات السابقة (Self-Learning Memory)
# ========================================================

class LearningMemory:
    """
    نظام تخزين وتعلم تلقائي للمهن والقرى والمراكز التي يكتبها المستخدم
    لتظهر له فورياً كمقترحات في المرات القادمة
    """
    def __init__(self, filepath=LEARNING_MEMORY_FILE):
        self.filepath = filepath
        self.memory = {
            "jobs": list(COMMON_JOBS),
            "villages_by_center": {},
            "centers_by_gov": {k: list(v) for k, v in GOVERNORATE_CENTERS.items()}
        }
        self.load()

    def load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "jobs" in data:
                        # دمج بدون تكرار
                        for j in data["jobs"]:
                            if j not in self.memory["jobs"]:
                                self.memory["jobs"].append(j)
                    if "villages_by_center" in data:
                        for c, vils in data["villages_by_center"].items():
                            if c not in self.memory["villages_by_center"]:
                                self.memory["villages_by_center"][c] = []
                            for v in vils:
                                if v not in self.memory["villages_by_center"][c]:
                                    self.memory["villages_by_center"][c].append(v)
                    if "centers_by_gov" in data:
                        for g, cens in data["centers_by_gov"].items():
                            if g not in self.memory["centers_by_gov"]:
                                self.memory["centers_by_gov"][g] = []
                            for c in cens:
                                if c not in self.memory["centers_by_gov"][g]:
                                    self.memory["centers_by_gov"][g].append(c)
            except Exception:
                pass

    def save(self):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.memory, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def learn_record(self, gov: str, center: str, village: str, job: str):
        """تعلم وحفظ أي إدخال جديد كتبه المستخدم"""
        changed = False

        job = job.strip()
        if job and job not in self.memory["jobs"]:
            self.memory["jobs"].insert(0, job)
            changed = True

        gov = gov.strip()
        center = center.strip()
        village = village.strip()

        if gov and center:
            if gov not in self.memory["centers_by_gov"]:
                self.memory["centers_by_gov"][gov] = []
            if center not in self.memory["centers_by_gov"][gov]:
                self.memory["centers_by_gov"][gov].append(center)
                changed = True

        if center and village:
            if center not in self.memory["villages_by_center"]:
                self.memory["villages_by_center"][center] = []
            if village not in self.memory["villages_by_center"][center]:
                self.memory["villages_by_center"][center].insert(0, village)
                changed = True

        if changed:
            self.save()

    def get_centers_for_gov(self, gov: str) -> list:
        return self.memory["centers_by_gov"].get(gov, [])

    def get_villages_for_center(self, center: str) -> list:
        return self.memory["villages_by_center"].get(center, [])

    def get_all_jobs(self) -> list:
        return self.memory["jobs"]


# كائن ذاكرة التعلم المشترك في التطبيق
memory = LearningMemory()
