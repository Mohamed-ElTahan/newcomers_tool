import sys
from pathlib import Path
import sqlite3
from typing import List, Dict, Optional

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.settings import COLUMNS, DB_NAME


class DatabaseManager:
    def __init__(self, db_path: str = DB_NAME):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """إنشاء جدول سجلات الجلسة المؤقتة إن لم يكن موجوداً ومزامنة أي أعمدة جديدة"""
        fields_sql = ", ".join([f'"{col}" TEXT' for col in COLUMNS if col != "م"])
        create_sql = f"""
        CREATE TABLE IF NOT EXISTS session_records (
            "م" INTEGER PRIMARY KEY,
            {fields_sql}
        )
        """
        conn = self._get_connection()
        try:
            conn.execute(create_sql)
            conn.commit()

            # التحقق من وجود جميع الأعمدة وإضافتها تلقائياً إن كانت قاعدة البيانات قديمة
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(session_records)")
            existing_cols = {row["name"] for row in cur.fetchall()}

            for col in COLUMNS:
                if col not in existing_cols:
                    conn.execute(f'ALTER TABLE session_records ADD COLUMN "{col}" TEXT')
            conn.commit()
        finally:
            conn.close()

    def clear_session(self):
        """تفريغ كامل لبيانات الجلسة الحالية"""
        conn = self._get_connection()
        try:
            conn.execute("DELETE FROM session_records")
            conn.commit()
        finally:
            conn.close()

    def insert_record(self, data: Dict[str, str]) -> int:
        """إضافة سجل جديد وإرجاع رقم المسلسل (م)"""
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute('SELECT MAX("م") FROM session_records')
            row = cur.fetchone()
            current_max = row[0] if row[0] is not None else 0

            serial = int(data.get("م")) if data.get("م") and str(data.get("م")).isdigit() else current_max + 1
            data["م"] = str(serial)

            cols = [col for col in COLUMNS]
            placeholders = ", ".join(["?"] * len(cols))
            cols_names = ", ".join([f'"{c}"' for c in cols])
            values = [data.get(c, "") for c in COLUMNS]

            sql = f'INSERT OR REPLACE INTO session_records ({cols_names}) VALUES ({placeholders})'
            conn.execute(sql, values)
            conn.commit()
            return serial
        finally:
            conn.close()

    def update_record(self, serial: int, data: Dict[str, str]):
        """تحديث بيانات سجل موجود بناءً على رقم المسلسل"""
        conn = self._get_connection()
        try:
            cols_to_update = [c for c in COLUMNS if c != "م"]
            set_clauses = [f'"{c}" = ?' for c in cols_to_update]
            values = [data.get(c, "") for c in cols_to_update]
            values.append(serial)

            sql = f'UPDATE session_records SET {", ".join(set_clauses)} WHERE "م" = ?'
            conn.execute(sql, values)
            conn.commit()
        finally:
            conn.close()

    def delete_record(self, serial: int):
        """حذف سجل بناءً على رقم المسلسل"""
        conn = self._get_connection()
        try:
            conn.execute('DELETE FROM session_records WHERE "م" = ?', (serial,))
            conn.commit()
        finally:
            conn.close()

    def get_all_records(self) -> List[Dict]:
        """استرجاع جميع سجلات الجلسة مرتبة تصاعدياً حسب رقم المسلسل"""
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute('SELECT * FROM session_records ORDER BY "م" ASC')
            rows = cur.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_max_serial(self) -> int:
        """الحصول على أعلى رقم مسلسل حالي"""
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute('SELECT MAX("م") FROM session_records')
            row = cur.fetchone()
            return row[0] if row[0] is not None else 0
        finally:
            conn.close()
