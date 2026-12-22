"""Kho dữ liệu của reTIME trên Neon (Postgres). Không phụ thuộc Streamlit.

Mỗi loại dữ liệu của một ngày là một dòng trong bảng du_lieu_ngay, nên lưu ngày này không đụng tới ngày khác:
    ns = nhân sự (csv) · may = máy (csv) · bn = bệnh nhân (json) · sched = lịch (json) · tk = số liệu thống kê (json, không có tên BN)
"""
import io
import json
import re

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

LOAI_NGAY = ('ns', 'may', 'bn', 'sched')
SHEET = {'ns': 'NhanSu', 'may': 'MayMoc', 'bn': 'BenhNhan', 'sched': 'LichTrinh'}
KHOA_CHUYEN = 720260001     # số bất kỳ, dùng chung cho mọi tiến trình khi chuyển dữ liệu

BANG = (
    """CREATE TABLE IF NOT EXISTS du_lieu_ngay (
        loai TEXT NOT NULL, ngay TEXT NOT NULL, noi_dung TEXT NOT NULL, so_luong INTEGER NOT NULL DEFAULT 0,
        nguoi TEXT NOT NULL DEFAULT '', sua_luc TIMESTAMPTZ NOT NULL DEFAULT now(), PRIMARY KEY (loai, ngay))""",
    """CREATE TABLE IF NOT EXISTS cau_hinh (
        khoa TEXT PRIMARY KEY, noi_dung TEXT NOT NULL, sua_luc TIMESTAMPTZ NOT NULL DEFAULT now())""",
    "CREATE TABLE IF NOT EXISTS nhat_ky (id TEXT PRIMARY KEY, thoi_gian TEXT NOT NULL, noi_dung TEXT NOT NULL)",
    """CREATE TABLE IF NOT EXISTS phien (
        ma TEXT PRIMARY KEY, tk TEXT NOT NULL, phien TEXT NOT NULL, het_han TIMESTAMPTZ NOT NULL)""",
)
LUU_NGAY = """INSERT INTO du_lieu_ngay (loai, ngay, noi_dung, so_luong, nguoi) VALUES (:loai, :ngay, :nd, :sl, :nguoi)
    ON CONFLICT (loai, ngay) DO UPDATE SET noi_dung = excluded.noi_dung, so_luong = excluded.so_luong, nguoi = excluded.nguoi, sua_luc = now()"""
LUU_CAU_HINH = """INSERT INTO cau_hinh (khoa, noi_dung) VALUES (:k, :nd)
    ON CONFLICT (khoa) DO UPDATE SET noi_dung = excluded.noi_dung, sua_luc = now()"""
THEM_NHAT_KY = "INSERT INTO nhat_ky (id, thoi_gian, noi_dung) VALUES (:id, :tg, :nd) ON CONFLICT (id) DO NOTHING"


def _json(d):
    return json.dumps(d, ensure_ascii=False)


def _dong_nk(d):
    return {'id': d['ID'], 'tg': d['Thoi_Gian'], 'nd': _json(d)}


class KhoNeon:
    def __init__(self, url):
        # psycopg 3; tắt prepared statement vì địa chỉ "-pooler" của Neon không giữ chúng giữa các lệnh
        self.may = create_engine(re.sub(r'^postgres(ql)?(\+\w+)?://', 'postgresql+psycopg://', url.strip()), pool_pre_ping=True,
                                 pool_size=3, max_overflow=5, pool_recycle=240, connect_args={'connect_timeout': 15, 'prepare_threshold': None})
        self._lam(lambda c: [c.execute(text(b)) for b in BANG])

    def _lam(self, viec):
        """Chạy `viec(kết nối)` trong một giao dịch. Neon vừa thức dậy có thể cắt kết nối cũ nên thử lại một lần;
        mọi lệnh ghi ở đây chạy hai lần vẫn cho cùng kết quả."""
        for lan in (1, 2):
            try:
                with self.may.begin() as c: return viec(c)
            except DBAPIError as e:
                if lan == 2 or not (e.connection_invalidated or type(e).__name__ in ('OperationalError', 'InterfaceError')): raise

    def _doc(self, sql, **k):
        return self._lam(lambda c: c.execute(text(sql), k).all())

    def _ghi(self, sql, **k):
        return self._lam(lambda c: c.execute(text(sql), k).rowcount)

    # ---- Dữ liệu theo ngày ----
    def doc_ngay(self, ngay):
        """{loại: (ngày có dữ liệu, nội dung)}: đúng ngày nếu có, không thì ngày gần nhất trước đó."""
        return {r[0]: (r[1], r[2]) for r in self._doc(
            "SELECT DISTINCT ON (loai) loai, ngay, noi_dung FROM du_lieu_ngay WHERE ngay <= :n AND loai <> 'tk' ORDER BY loai, ngay DESC", n=ngay)}

    def doc_mot(self, loai, ngay):
        r = self._doc("SELECT noi_dung FROM du_lieu_ngay WHERE loai = :l AND ngay = :n", l=loai, n=ngay)
        return r[0][0] if r else None

    def luu_ngay(self, loai, ngay, noi_dung, so_luong=0, nguoi=""):
        self._ghi(LUU_NGAY, loai=loai, ngay=ngay, nd=noi_dung, sl=so_luong, nguoi=nguoi)

    def xoa_ngay(self, loai, ngay):
        self._ghi("DELETE FROM du_lieu_ngay WHERE loai = :l AND ngay = :n", l=loai, n=ngay)

    def ngay_co_bn(self):
        return {r[0]: r[1] for r in self._doc("SELECT ngay, so_luong FROM du_lieu_ngay WHERE loai = 'bn' AND so_luong > 0")}

    def tat_ca(self, loai):
        return [(r[0], r[1]) for r in self._doc("SELECT ngay, noi_dung FROM du_lieu_ngay WHERE loai = :l ORDER BY ngay", l=loai)]

    # ---- Thống kê ----
    def thang_co_tk(self):
        return [r[0] for r in self._doc("SELECT DISTINCT substr(ngay, 1, 7) FROM du_lieu_ngay WHERE loai = 'tk' ORDER BY 1 DESC")]

    def doc_tk(self, thang):
        return {r[0]: json.loads(r[1]) for r in self._doc(
            "SELECT ngay, noi_dung FROM du_lieu_ngay WHERE loai = 'tk' AND substr(ngay, 1, 7) = :t ORDER BY ngay", t=thang)}

    def lich_thieu_tk(self):
        return [r[0] for r in self._doc("""SELECT ngay FROM du_lieu_ngay WHERE loai = 'sched'
            AND ngay NOT IN (SELECT ngay FROM du_lieu_ngay WHERE loai = 'tk') ORDER BY ngay""")]

    # ---- Cấu hình, tài khoản ----
    def doc_cau_hinh(self, khoa):
        r = self._doc("SELECT noi_dung FROM cau_hinh WHERE khoa = :k", k=khoa)
        return json.loads(r[0][0]) if r else None

    def luu_cau_hinh(self, khoa, d):
        self._ghi(LUU_CAU_HINH, k=khoa, nd=_json(d))

    def sua_cau_hinh(self, khoa, ham):
        """Đọc, cho `ham(d)` sửa tại chỗ rồi lưu; khóa dòng để hai người sửa cùng lúc không mất thay đổi của nhau.
        `ham` trả về chuỗi lỗi thì không lưu. Trả về (lỗi, nội dung mới)."""
        def viec(c):
            d = json.loads(c.execute(text("SELECT noi_dung FROM cau_hinh WHERE khoa = :k FOR UPDATE"), {'k': khoa}).scalar_one())
            loi = ham(d)
            if not loi: c.execute(text(LUU_CAU_HINH), {'k': khoa, 'nd': _json(d)})
            return loi, d
        return self._lam(viec)

    def gianh_viec(self, khoa, gia_tri):
        """True nếu là nơi đầu tiên đổi `khoa` sang `gia_tri` (vd: mỗi ngày chỉ một nơi chạy sao lưu)."""
        return self._ghi("""INSERT INTO cau_hinh (khoa, noi_dung) VALUES (:k, :g) ON CONFLICT (khoa) DO UPDATE
            SET noi_dung = excluded.noi_dung, sua_luc = now() WHERE cau_hinh.noi_dung <> excluded.noi_dung""", k=khoa, g=_json(gia_tri)) == 1

    # ---- Nhật ký ----
    def them_nhat_ky(self, ds):
        self._lam(lambda c: [c.execute(text(THEM_NHAT_KY), _dong_nk(d)) for d in ds])

    def doc_nhat_ky(self, tu):
        return [json.loads(r[0]) for r in self._doc("SELECT noi_dung FROM nhat_ky WHERE thoi_gian >= :t ORDER BY thoi_gian DESC", t=tu)]

    # ---- Phiên đăng nhập (chỉ lưu mã băm, không lưu mã thật) ----
    def tao_phien(self, ma, tk, phien, so_gio):
        self._ghi("INSERT INTO phien (ma, tk, phien, het_han) VALUES (:m, :t, :p, now() + make_interval(hours => :g))", m=ma, t=tk, p=phien, g=so_gio)

    def doc_phien(self, ma):
        r = self._doc("SELECT tk, phien FROM phien WHERE ma = :m AND het_han > now()", m=ma)
        return tuple(r[0]) if r else None

    def xoa_phien(self, ma):
        self._ghi("DELETE FROM phien WHERE ma = :m", m=ma)

    def don_dep(self, han, han_tk):
        def viec(c):
            c.execute(text("DELETE FROM du_lieu_ngay WHERE (loai <> 'tk' AND ngay < :h) OR (loai = 'tk' AND ngay < :t)"), {'h': han, 't': han_tk})
            c.execute(text("DELETE FROM nhat_ky WHERE thoi_gian < :h"), {'h': han})
            c.execute(text("DELETE FROM phien WHERE het_han < now()"))
        self._lam(viec)


# ---- Chuyển dữ liệu từ Google Sheets (chạy một lần) ----
def _chu(v):
    if v is None or (not isinstance(v, (list, dict)) and pd.isna(v)): return ""
    return v if isinstance(v, (bool, int, float)) else str(v)


def _so(v):
    try: v = float(v)
    except (TypeError, ValueError): return 0.0
    return v if v == v else 0.0


def sheet_sang_ngay(loai, df, tu_ngay):
    """Bảng Google Sheets (nhiều ngày) -> [(ngày, nội dung, số lượng)] đúng dạng app đang lưu."""
    if df is None or df.empty or 'Date' not in df.columns: return []
    kq, ngay = [], df['Date'].astype(str).str[:10]
    for d in sorted(set(ngay)):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', d) or d < tu_ngay: continue
        nhom = df[ngay == d].drop(columns=['Date'])
        if loai in ('ns', 'may'): kq.append((d, nhom.to_csv(index=False), len(nhom)))
        elif loai == 'bn':
            ds = [{k: _chu(v) for k, v in r.items()} | {'Created_At': _so(r.get('Created_At')), 'Ma_BN': str(_chu(r.get('Ma_BN'))), 'Ten_BN': str(_chu(r.get('Ten_BN')))}
                  for r in nhom.to_dict('records')]
            kq.append((d, _json(ds), len(ds)))
        else:
            nhom = nhom.copy()
            for cot in ('Start', 'Finish'): nhom[cot] = pd.to_datetime(nhom[cot], errors='coerce')
            nhom = nhom.dropna(subset=['Start', 'Finish'])
            if len(nhom): kq.append((d, nhom.to_json(orient='records', date_format='iso'), len(nhom)))
    return kq


def _json_o(df):
    try: return json.loads(str(df.iloc[0]['Config_JSON']))
    except Exception: return None


def chuyen_tu_sheet(kho, doc, tu_ngay, tao_tai_khoan):
    """Chép dữ liệu cũ sang Neon nếu chưa chép. `doc(tên trang)` trả về (trạng thái, df); 'loi' là đọc hỏng.
    `tao_tai_khoan(cấu hình cũ, tài khoản cũ)` trả về dict tài khoản. Tất cả nằm trong một giao dịch: hỏng giữa chừng thì coi như chưa chép."""
    if kho.doc_cau_hinh('da_chuyen'): return None
    bang = {}
    for ten in (*SHEET.values(), 'CauHinhAdmin', 'TaiKhoan', 'NhatKy'):
        tt, df = doc(ten)
        if tt == 'loi': raise RuntimeError(f"Chưa đọc được trang {ten} trên Google Sheets")
        bang[ten] = df if tt == 'ok' else None
    cu, tk = (None if bang[t] is None else _json_o(bang[t]) for t in ('CauHinhAdmin', 'TaiKhoan'))
    for ten, d in (('CauHinhAdmin', cu), ('TaiKhoan', tk)):
        if bang[ten] is not None and d is None: raise RuntimeError(f"Trang {ten} trên Google Sheets không đọc được nội dung")

    def viec(c):
        c.execute(text("SELECT pg_advisory_xact_lock(:k)"), {'k': KHOA_CHUYEN})
        if c.execute(text("SELECT 1 FROM cau_hinh WHERE khoa = 'da_chuyen'")).first(): return None
        dem = {}
        for loai, ten in SHEET.items():
            ds = sheet_sang_ngay(loai, bang[ten], tu_ngay)
            dem[loai] = len(ds)
            for ngay, nd, sl in ds: c.execute(text(LUU_NGAY), {'loai': loai, 'ngay': ngay, 'nd': nd, 'sl': sl, 'nguoi': 'Chuyển từ Google Sheets'})
        if cu: c.execute(text(LUU_CAU_HINH), {'k': 'he_thong', 'nd': _json({k: v for k, v in cu.items() if not k.startswith('admin_') and k != 'is_default_pw'})})
        kho_tk = tao_tai_khoan(cu, tk)
        c.execute(text(LUU_CAU_HINH), {'k': 'tai_khoan', 'nd': _json(kho_tk)})
        dem['tai_khoan'], dem['nhat_ky'] = len(kho_tk['users']), 0
        if bang['NhatKy'] is not None and 'ID' in bang['NhatKy'].columns:
            for d in bang['NhatKy'].to_dict('records'):
                d = {k: str(_chu(v)) for k, v in d.items()}
                if d['ID'] and d.get('Thoi_Gian', '') >= tu_ngay:
                    c.execute(text(THEM_NHAT_KY), _dong_nk(d)); dem['nhat_ky'] += 1
        c.execute(text(LUU_CAU_HINH), {'k': 'da_chuyen', 'nd': _json(dem)})
        return dem
    return kho._lam(viec)


def _o_sheet(v):
    """Chữ bắt đầu bằng = + - @ phải là chữ, không để Google Sheets chạy như công thức."""
    return "'" + v if isinstance(v, str) and len(v) > 1 and v[0] in '=+-@' else v


def bang_sao_luu(kho):
    """{tên trang: DataFrame} gồm toàn bộ dữ liệu đang có, cùng dạng với Google Sheets trước đây."""
    kq = {}
    for loai, ten in SHEET.items():
        phan = []
        for ngay, nd in kho.tat_ca(loai):
            df = pd.read_csv(io.StringIO(nd)) if loai in ('ns', 'may') else pd.DataFrame(json.loads(nd))
            if not df.empty: phan.append(df.assign(Date=ngay))
        if phan: kq[ten] = pd.concat(phan, ignore_index=True).map(_o_sheet)
    tk = kho.doc_cau_hinh('tai_khoan') or {'admin': {}, 'users': {}}
    for u in (tk['admin'], *tk['users'].values()):      # không chép mã băm mật khẩu ra ngoài
        for k in ('mat_khau', 'phien'): u.pop(k, None)
    kq['HeThong'] = pd.DataFrame([{'Khoa': k, 'Config_JSON': _json(d)} for k, d in (('he_thong', kho.doc_cau_hinh('he_thong')), ('tai_khoan', tk))])
    tk = [{'Date': ngay, 'Config_JSON': nd} for ngay, nd in kho.tat_ca('tk')]
    if tk: kq['ThongKe'] = pd.DataFrame(tk)
    return kq
