"""Lõi thuật toán xếp lịch của reTIME (không phụ thuộc Streamlit).

Mọi mốc giờ trong file này là số phút tính từ 00:00 (vd 07:10 = 430).

- xep_giu_lich : xếp lại nhưng giữ khung giờ cũ, chỉ dời lượt nào không còn hợp lệ.
- xep_moi      : bỏ lịch cũ, thử nhiều phương án và lấy phương án gọn nhất.
- de_xuat      : khi chỉnh tay một lượt, tìm các lượt bị ảnh hưởng và gợi ý giờ mới.
- kiem_tra     : liệt kê mọi xung đột đang có trong một lịch.
"""
import heapq
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field, replace

KHAM = "Khám bệnh"
CUOI_NGAY = 23 * 60 + 59
KHONG_MAY = ('', 'Không', 'Không dùng máy')


def phut(hhmm):
    h, m = str(hhmm).split(':')[:2]
    return int(h) * 60 + int(m)


def gio(p):
    return f"{int(p) // 60:02d}:{int(p) % 60:02d}"


@dataclass(eq=False)
class Luot:
    """Một lượt khám hoặc thủ thuật của một bệnh nhân."""
    ma_bn: str
    viec: str
    nv: str = ''
    bd: int = 0
    tt: int = 0            # phút nhân viên thao tác
    cho: int = 0           # phút chờ / lưu máy
    may: str = ''
    cuoi: bool = False     # thủ thuật phải xếp sau cùng
    ten_bn: str = ''
    may_so: int = 0        # máy số mấy (chỉ để hiển thị)
    chinh_tay: str = ''    # tên người đã chỉnh giờ bằng tay
    thay_doi: str = ''
    gio_cu: str = ''
    hen: object = None     # khám: giờ hẹn đã dùng khi xếp ('' = không hẹn, None = lịch cũ không ghi)

    @property
    def kt_tt(self):
        return self.bd + self.tt

    @property
    def kt(self):
        return self.bd + self.tt + self.cho

    @property
    def khoa(self):
        return (self.ma_bn, self.viec)


@dataclass
class BoiCanh:
    """Dữ liệu đầu vào của một ngày."""
    bn: dict                      # ma -> {ten, bs, y_lenh, uu_tien, kham, gio_kham, gio_rv, tao}
    dm: dict                      # tên thủ thuật -> {tt, cho, vai, may, cuoi}
    ds_bs: list
    ds_ktv: list
    ca: dict                      # nv -> [(bd, kt)] giờ làm trong ca
    ca_tc: dict                   # nv -> giờ trong ca + tăng ca
    ca_hc: dict                   # nv -> giờ hành chính
    co_tc: set
    so_may: dict
    tg_kham: int = 5
    sau_kham: int = 6
    nghi: int = 2
    ten_nv: dict = field(default_factory=dict)

    def nv_ten(self, nv):
        return self.ten_nv.get(nv, nv)

    def uu_tien(self, l):
        b = self.bn.get(l.ma_bn)
        return bool(b) and l.viec in b['uu_tien']

    def ung_vien(self, l):
        """Nhân viên được phép làm lượt này."""
        if l.viec == KHAM or self.dm.get(l.viec, {}).get('vai') == 'BS':
            b = self.bn.get(l.ma_bn)
            return [b['bs']] if b else list(self.ds_bs)
        return list(self.ds_ktv)

    def cac_khung(self, l):
        """Các khung giờ được dùng, theo thứ tự ưu tiên."""
        if self.uu_tien(l):
            return [self.ca_hc]
        return [self.ca, self.ca_tc] if self.co_tc else [self.ca]

    def khung_rong(self, l):
        return self.ca_hc if self.uu_tien(l) else self.ca_tc

    def tao_luot(self, ma, viec):
        b = self.bn[ma]
        if viec == KHAM:
            return Luot(ma, KHAM, tt=self.tg_kham, ten_bn=b['ten'])
        p = self.dm[viec]
        return Luot(ma, viec, tt=p['tt'], cho=p['cho'], may=p['may'], cuoi=p['cuoi'], ten_bn=b['ten'])


def nam_trong(ivs, a, b):
    return any(x <= a and b <= y for x, y in ivs)


# Mỗi phút trong ngày là một bit: tìm giờ trống bằng phép AND/dịch bit thay vì dò từng khoảng.
CA_NGAY = (1 << 2000) - 1


def _doan(a, b):
    """Bit của các phút trong [a, b)."""
    a = max(a, 0)
    return ((1 << (b - a)) - 1) << a if b > a else 0


def _du_cho(trong, d):
    """Bit của các phút t mà cả đoạn [t, t+d) đều trống."""
    n = 1
    while n < d:
        k = min(n, d - n)
        trong &= trong >> k
        n += k
    return trong


class SoLich:
    """Sổ các lượt đã đặt, tra nhanh theo bệnh nhân, nhân viên và máy."""

    def __init__(self, bc):
        self.bc = bc
        self.theo_bn = defaultdict(list)
        self.theo_nv = defaultdict(list)
        self.theo_may = defaultdict(list)
        self.tai = defaultdict(int)
        self.dem = defaultdict(int)
        self._ban_bn = defaultdict(int)     # bit các phút bận của BN / nhân viên
        self._ban_nv = defaultdict(int)
        self._muc = {}                      # máy -> [.., bit các phút có từ k máy đang bận, ..]
        self._nho_nv, self._nho_may, self._nho_khung = {}, {}, {}

    def _bit_bn(self, l):
        return _doan(l.bd, l.kt + self.khoang(l))

    def _bit_nv(self, l):
        return _doan(l.bd, l.kt_tt + self.bc.nghi)

    def _them_muc(self, may, doan):
        muc = self._muc.get(may)
        if muc is None:
            muc = self._muc[may] = [CA_NGAY] + [0] * max(0, self.bc.so_may.get(may, 1))
        for k in range(len(muc) - 1, 0, -1):
            muc[k] |= muc[k - 1] & doan

    def them(self, l):
        self.theo_bn[l.ma_bn].append(l)
        self.theo_nv[l.nv].append(l)
        self._ban_bn[l.ma_bn] |= self._bit_bn(l)
        self._ban_nv[l.nv] |= self._bit_nv(l)
        self._nho_nv.pop(l.nv, None)
        if l.may:
            self.theo_may[l.may].append(l)
            self._them_muc(l.may, _doan(l.bd, l.kt))
            self._nho_may.pop(l.may, None)
        if l.viec != KHAM:
            self.tai[l.nv] += l.tt
            self.dem[l.nv] += 1

    def bo(self, l):
        self.theo_bn[l.ma_bn].remove(l)
        self.theo_nv[l.nv].remove(l)
        for bang, khoa, ds, bit in ((self._ban_bn, l.ma_bn, self.theo_bn[l.ma_bn], self._bit_bn),
                                    (self._ban_nv, l.nv, self.theo_nv[l.nv], self._bit_nv)):
            bang[khoa] = 0
            for o in ds:
                bang[khoa] |= bit(o)
        self._nho_nv.pop(l.nv, None)
        if l.may:
            self.theo_may[l.may].remove(l)
            self._muc.pop(l.may, None)
            self._nho_may.pop(l.may, None)
            for o in self.theo_may[l.may]:
                self._them_muc(l.may, _doan(o.bd, o.kt))
        if l.viec != KHAM:
            self.tai[l.nv] -= l.tt
            self.dem[l.nv] -= 1

    def tat_ca(self):
        return [l for ds in self.theo_bn.values() for l in ds]

    def khoang(self, l):
        """Khoảng cách tối thiểu sau lượt l trước lượt kế tiếp của cùng bệnh nhân."""
        return self.bc.sau_kham if l.viec == KHAM else self.bc.nghi

    def gioi_han(self, l):
        """(sớm nhất được bắt đầu, muộn nhất phải kết thúc) theo thứ tự khám -> thủ thuật -> xếp cuối."""
        khac = [o for o in self.theo_bn.get(l.ma_bn, ()) if o is not l]
        b = self.bc.bn.get(l.ma_bn) or {}
        nghi = self.bc.nghi
        if l.viec == KHAM:
            den = min((o.bd - self.bc.sau_kham for o in khac if o.viec != KHAM), default=CUOI_NGAY)
            return 0, den
        tu, den = 0, CUOI_NGAY
        if not b.get('kham', True) and b.get('gio_kham') is not None and not l.chinh_tay:
            tu = b['gio_kham']
        for o in khac:
            if o.viec == KHAM:
                tu = max(tu, o.kt + self.bc.sau_kham)
            elif l.cuoi and not o.cuoi:
                tu = max(tu, o.kt + nghi)
            elif o.cuoi and not l.cuoi:
                den = min(den, o.bd - nghi)
        return tu, den

    def _het_may(self, l):
        """True nếu l không còn máy trống suốt [l.bd, l.kt)."""
        muc = self._muc.get(l.may) or [CA_NGAY] + [0] * max(0, self.bc.so_may.get(l.may, 1))
        return bool(muc[-1] & _doan(l.bd, l.kt))

    def _cho_trong(self, l, tu, den, khung, nvs):
        """[(nv, bit các giờ bắt đầu hợp lệ trong tu..den)]. l phải chưa nằm trong sổ."""
        dai = l.tt + l.cho
        chung = _doan(tu, den - dai + 1) & _du_cho(CA_NGAY & ~self._ban_bn.get(l.ma_bn, 0), dai + self.khoang(l))
        if chung and l.may:
            nho = self._nho_may.setdefault(l.may, {})
            if dai not in nho:
                muc = self._muc.get(l.may) or [CA_NGAY] + [0] * max(0, self.bc.so_may.get(l.may, 1))
                nho[dai] = _du_cho(CA_NGAY & ~muc[-1], dai)
            chung &= nho[dai]
        if not chung:
            return []
        kq, can = [], l.tt + self.bc.nghi
        for s in nvs:
            nho = self._nho_nv.setdefault(s, {})
            if can not in nho:
                nho[can] = _du_cho(CA_NGAY & ~self._ban_nv.get(s, 0), can)
            m = chung & nho[can]
            if m and khung is not None:
                k = (id(khung), s, dai)
                if k not in self._nho_khung:
                    self._nho_khung[k] = sum(_doan(x, y - dai + 1) for x, y in khung.get(s, ()))
                m &= self._nho_khung[k]
            if m:
                kq.append((s, m))
        return kq

    def _chon_nv(self, cho, t, uu_nv):
        ds = [s for s, m in cho if m >> t & 1]
        return uu_nv if uu_nv in ds else min(ds, key=lambda s: (self.tai[s], self.dem[s]))

    def tim_xuoi(self, l, tu, den, khung, nvs, uu_nv=None):
        """(giờ, nv) sớm nhất từ `tu`, kết thúc trước `den`. khung=None: bỏ qua giờ làm việc."""
        cho = self._cho_trong(l, tu, den, khung, nvs)
        if not cho:
            return None
        t = min((m & -m).bit_length() - 1 for _, m in cho)
        return t, self._chon_nv(cho, t, uu_nv)

    def tim_gan(self, l, moc, tu, den, khung, nvs, uu_nv=None):
        """(giờ, nv) gần mốc `moc` nhất trong khoảng tu..den."""
        cho = self._cho_trong(l, tu, den, khung, nvs)
        if not cho:
            return None
        gan = []
        for _, m in cho:
            sau, truoc = m >> moc, m & _doan(0, moc)
            if sau:
                gan.append(moc + (sau & -sau).bit_length() - 1)
            if truoc:
                gan.append(truoc.bit_length() - 1)
        t = min(gan, key=lambda x: (abs(x - moc), -x))
        return t, self._chon_nv(cho, t, uu_nv)

    def ly_do(self, l):
        """[(lý do, [các lượt gây vướng])] nếu đặt l (chưa có trong sổ) đúng tại giờ hiện tại của nó."""
        bc, kq = self.bc, []
        for o in self.theo_bn.get(l.ma_bn, ()):
            if o is l:
                continue
            if l.bd < o.kt + self.khoang(o) and o.bd < l.kt + self.khoang(l):
                sat = "BN trùng giờ với" if l.bd < o.kt and o.bd < l.kt else "Chưa đủ thời gian nghỉ của BN so với"
                kq.append((f"{sat} {o.viec} ({gio(o.bd)}-{gio(o.kt)})", [o]))
            elif o.viec == KHAM and l.bd < o.bd:
                kq.append((f"Phải làm sau Khám bệnh ({gio(o.bd)})", [o]))
            elif l.viec == KHAM and o.bd < l.bd:
                kq.append((f"Khám bệnh phải trước {o.viec} ({gio(o.bd)})", [o]))
            elif KHAM not in (l.viec, o.viec):
                if l.cuoi and not o.cuoi and o.bd > l.bd:
                    kq.append((f"{l.viec} phải xếp sau {o.viec} ({gio(o.bd)})", [o]))
                elif o.cuoi and not l.cuoi and l.bd > o.bd:
                    kq.append((f"Phải xếp trước {o.viec} ({gio(o.bd)})", [o]))
        for o in self.theo_nv.get(l.nv, ()):
            if o is not l and l.bd < o.kt_tt + bc.nghi and o.bd < l.kt_tt + bc.nghi:
                sat = "đang làm" if l.bd < o.kt_tt and o.bd < l.kt_tt else "chưa đủ thời gian chuyển lượt với"
                kq.append((f"{bc.nv_ten(l.nv)} {sat} {o.viec} của {o.ten_bn} ({gio(o.bd)}-{gio(o.kt_tt)})", [o]))
        if l.may and self._het_may(l):
            ds = [o for o in self.theo_may[l.may] if o is not l and o.bd < l.kt and o.kt > l.bd]
            kq.append((f"Hết {l.may} trống ({bc.so_may.get(l.may, 1)} máy)", ds))
        return kq


# ----------------------------------------------------------------------
# XẾP LỊCH
# ----------------------------------------------------------------------
@dataclass
class KetQua:
    luot: list
    loi: list                       # [(ma_bn, viec, 'kham' | 'cho_kham' | 'hc' | 'thuong' | 'chinh_tay')]
    giu: int = 0
    doi: int = 0
    moi: int = 0

    def dem_lai(self):
        self.giu = sum(1 for l in self.luot if not l.thay_doi)
        self.moi = sum(1 for l in self.luot if l.thay_doi == "Mới")
        self.doi = len(self.luot) - self.giu - self.moi
        return self

    def ghi_hen(self, bc):
        for l in self.luot:
            if l.viec == KHAM:
                h = bc.bn[l.ma_bn]['gio_kham']
                l.hen = '' if h is None else gio(h)
        return self


def _viec_can_lam(bc, ma):
    return [v for v in bc.bn[ma]['y_lenh'] if v in bc.dm]


def _quet(so, viecs, khung, lech=None, tu=None):
    """Lặp: đặt lượt nào bắt đầu được sớm nhất. Trả về các lượt không đặt được.

    Đặt thêm lượt chỉ làm giờ sớm nhất của các lượt khác lùi lại, nên chỉ cần tính lại lượt ở đầu hàng đợi.
    """
    bc, hang, hong, nvs = so.bc, [], [], {}

    def day(i, l, t0):
        lo, den = so.gioi_han(l)
        r = so.tim_xuoi(l, max(t0, lo, (tu or {}).get(l.khoa, 0)), den, khung, nvs[i])
        if r is None:
            hong.append(l)
            return None
        return r

    def khoa(i, l, t):
        rv = bc.bn[l.ma_bn].get('gio_rv')
        return (t + (lech or {}).get(l.khoa, 0), rv if rv is not None else CUOI_NGAY, i, t)

    for i, l in enumerate(viecs):
        nvs[i] = bc.ung_vien(l)
        r = day(i, l, 0)
        if r:
            heapq.heappush(hang, khoa(i, l, r[0]))
    while hang:
        _, _, i, t = heapq.heappop(hang)
        l = viecs[i]
        r = day(i, l, t)
        if r is None:
            continue
        if r[0] > t:
            heapq.heappush(hang, khoa(i, l, r[0]))
            continue
        l.bd, l.nv = r
        so.them(l)
    return hong


def _dat_kham(so, l, tu, den=CUOI_NGAY):
    for khung in (so.bc.ca, so.bc.ca_tc):
        r = so.tim_xuoi(l, tu, den, khung, so.bc.ung_vien(l))
        if r:
            l.bd, l.nv = r
            so.them(l)
            return True
    return False


def _xep_kham_moi(so, ds_ma, loi, thu_tu=None):
    """Xếp khám cho danh sách BN: BN hẹn giờ trước, còn lại theo ưu tiên rồi thứ tự nhập."""
    bn, hong = so.bc.bn, set()
    hen = sorted((m for m in ds_ma if bn[m]['gio_kham'] is not None), key=lambda m: bn[m]['gio_kham'])
    tu_do = sorted((m for m in ds_ma if bn[m]['gio_kham'] is None),
                   key=lambda m: (0 if bn[m]['uu_tien'] else 1, thu_tu[m] if thu_tu else 0, bn[m]['tao']))
    for m in hen + tu_do:
        if not _dat_kham(so, so.bc.tao_luot(m, KHAM), bn[m]['gio_kham'] or 0):
            hong.add(m)
            loi.append((m, KHAM, 'kham'))
            loi.extend((m, v, 'cho_kham') for v in _viec_can_lam(so.bc, m))
    return hong


def _xep_thu_thuat(so, viecs, loi, lech=None, tu=None):
    """Thủ thuật thường trước, thủ thuật xếp cuối sau; trong mỗi nhóm ưu tiên trước."""
    bc = so.bc
    for cuoi in (False, True):
        nhom = [l for l in viecs if l.cuoi == cuoi]
        uu = [l for l in nhom if bc.uu_tien(l)]
        thuong = [l for l in nhom if not bc.uu_tien(l)]
        loi.extend((l.ma_bn, l.viec, 'hc') for l in _quet(so, uu, bc.ca_hc, lech, tu))
        hong = _quet(so, thuong, bc.ca, lech, tu)
        if hong and tu:
            hong = _quet(so, hong, bc.ca, lech)
        if hong and bc.co_tc:
            hong = _quet(so, hong, bc.ca_tc, lech)
        loi.extend((l.ma_bn, l.viec, 'thuong') for l in hong)


def diem(bc, luot, loi):
    """Điểm của một lịch, càng nhỏ càng tốt: (số lượt không xếp được, số lượt tăng ca, tổng phút)."""
    dau, cuoi, tc = {}, {}, 0
    for l in luot:
        dau[l.ma_bn] = min(dau.get(l.ma_bn, CUOI_NGAY), l.bd)
        cuoi[l.ma_bn] = max(cuoi.get(l.ma_bn, 0), l.kt)
        tc += l.nv in bc.co_tc and not nam_trong(bc.ca.get(l.nv, ()), l.bd, l.kt)
    return len(loi), tc, sum(cuoi[m] - dau[m] + cuoi[m] for m in dau)


def thong_ke(luot):
    """(số phút trung bình một BN ở khoa, giờ kết thúc lượt cuối cùng)."""
    dau, cuoi = {}, {}
    for l in luot:
        dau[l.ma_bn] = min(dau.get(l.ma_bn, CUOI_NGAY), l.bd)
        cuoi[l.ma_bn] = max(cuoi.get(l.ma_bn, 0), l.kt)
    if not dau:
        return 0, 0
    return sum(cuoi[m] - dau[m] for m in dau) / len(dau), max(cuoi.values())


def xep_moi(bc, cu=(), giay=4.0, toi_da=300, hat=2026):
    """Xếp lại toàn bộ từ đầu, thử nhiều phương án trong `giay` giây và lấy phương án tốt nhất."""
    rnd, han, tot = random.Random(hat), time.perf_counter() + giay, None
    tong = {m: sum(bc.dm[v]['tt'] + bc.dm[v]['cho'] for v in _viec_can_lam(bc, m)) for m in bc.bn}
    for lan in range(toi_da):
        if lan and time.perf_counter() > han:
            break
        # `lech`: số phút ưu tiên/lùi của từng BN khi chọn lượt kế tiếp. Lần đầu không lệch; vài lần sau
        # thử ngẫu nhiên; từ đó về sau chỉ sửa một phần nhỏ của phương án tốt nhất.
        if not lan:
            le = {m: 0.0 for m in bc.bn}
        elif lan < 6:
            he_so, bien = rnd.choice((0, 0.3, 0.6, 1.0)), rnd.choice((15, 45, 120))
            le = {m: rnd.uniform(0, bien) - he_so * tong[m] for m in bc.bn}
        else:
            le = dict(tot[3])
            for m in rnd.sample(list(le), max(1, len(le) // rnd.choice((5, 10, 20)))):
                le[m] += rnd.uniform(-90, 90)
        thu_tu = le
        lech = {(m, v): le[m] for m in bc.bn for v in _viec_can_lam(bc, m)}
        so, loi = SoLich(bc), []
        hong = _xep_kham_moi(so, [m for m in bc.bn if bc.bn[m]['kham']], loi, thu_tu)
        viecs = [bc.tao_luot(m, v) for m in sorted(bc.bn, key=lambda x: bc.bn[x]['tao'])
                 if m not in hong for v in _viec_can_lam(bc, m)]
        _xep_thu_thuat(so, viecs, loi, lech)
        d = diem(bc, so.tat_ca(), loi)
        if tot is None or d <= tot[0]:
            tot = (d, so.tat_ca(), loi, le)
    gio_truoc = {l.khoa: l for l in cu}
    for l in tot[1]:
        c = gio_truoc.get(l.khoa)
        if c is None:
            l.thay_doi = "Mới"
        elif c.bd != l.bd:
            l.thay_doi, l.gio_cu = "Đổi giờ", gio(c.bd)
        elif c.nv != l.nv:
            l.thay_doi, l.gio_cu = "Đổi NV", bc.nv_ten(c.nv)
    return KetQua(tot[1], tot[2]).dem_lai().ghi_hen(bc)


def _doi_cho(so, l, cu):
    """Đặt lại lượt l ở giờ gần giờ cũ nhất. Trả về True nếu đặt được."""
    bc = so.bc
    for khung in bc.cac_khung(l):
        tu, den = so.gioi_han(l)
        r = so.tim_gan(l, cu.bd, tu, den, khung, bc.ung_vien(l), cu.nv)
        if r:
            l.bd, l.nv = r
            if r != (cu.bd, cu.nv):
                l.chinh_tay = ''
            if l.bd != cu.bd:
                l.thay_doi, l.gio_cu = "Đổi giờ", gio(cu.bd)
            elif l.nv != cu.nv:
                l.thay_doi, l.gio_cu = "Đổi NV", bc.nv_ten(cu.nv)
            so.them(l)
            return True
    return False


def _giu_cho(so, l):
    """Đặt lượt l đúng giờ và đúng nhân viên cũ nếu còn hợp lệ."""
    bc = so.bc
    tu, den = so.gioi_han(l)
    if l.bd < tu or l.kt > den:
        return False
    if l.chinh_tay and l.nv in bc.ds_bs + bc.ds_ktv:
        khung = None                    # giờ chỉnh tay: tôn trọng cả nhân viên và giờ ngoài ca
    elif l.nv in bc.ung_vien(l):
        khung = bc.khung_rong(l)
    else:
        return False                    # phải đổi người: để sau, tránh chiếm chỗ của lượt đang ổn định
    if not so.tim_xuoi(l, l.bd, l.kt, khung, [l.nv]):
        return False
    so.them(l)
    return True


def _kham_bn_cu(so, ma, kham_cu, cho_giu, loi):
    """Xếp khám cho BN cũ (mới bật khám, đổi giờ hẹn, giờ cũ hỏng) sao cho ít phải dời thủ thuật nhất."""
    bc, b = so.bc, so.bc.bn[ma]
    l = bc.tao_luot(ma, KHAM)
    da_dat = [o for o in so.theo_bn.get(ma, ())]        # các lượt chỉnh tay đã giữ
    for o in da_dat:
        so.bo(o)
    tts = sorted(da_dat + cho_giu, key=lambda x: x.bd)
    moc_cu = kham_cu.bd if kham_cu else None
    if b['gio_kham'] is not None:
        xong = _dat_kham(so, l, b['gio_kham'])
    else:
        xong = False
        for han in [x.bd - bc.sau_kham for x in tts] + [CUOI_NGAY]:
            if moc_cu is None:
                xong = _dat_kham(so, l, 0, han)
            else:
                for khung in (bc.ca, bc.ca_tc):
                    r = so.tim_gan(l, moc_cu, 0, han, khung, bc.ung_vien(l), kham_cu.nv)
                    if r:
                        l.bd, l.nv = r
                        so.them(l)
                        xong = True
                        break
            if xong:
                break
    if not xong:
        loi.append((ma, KHAM, 'kham'))
        loi.extend((ma, v, 'cho_kham') for v in _viec_can_lam(bc, ma))
        return None
    if moc_cu is None:
        l.thay_doi = "Mới"
    elif l.bd != moc_cu:
        l.thay_doi, l.gio_cu = "Đổi giờ", gio(moc_cu)
    elif l.nv != kham_cu.nv:
        l.thay_doi, l.gio_cu = "Đổi NV", bc.nv_ten(kham_cu.nv)
    return tts


def xep_giu_lich(bc, cu):
    """Xếp lịch nhưng giữ nguyên các khung giờ đã có, chỉ dời lượt nào không còn hợp lệ."""
    goc, ung = {}, []
    for c in cu:
        b = bc.bn.get(c.ma_bn)
        if not b or c.khoa in goc:
            continue
        if (not b['kham']) if c.viec == KHAM else (c.viec not in b['y_lenh'] or c.viec not in bc.dm):
            continue
        goc[c.khoa] = c
        l = bc.tao_luot(c.ma_bn, c.viec)
        l.bd, l.nv, l.chinh_tay, l.may_so, l.hen = c.bd, c.nv, c.chinh_tay, c.may_so, c.hen
        ung.append(l)
    if not goc:
        return xep_moi(bc)

    so, loi = SoLich(bc), []
    ung.sort(key=lambda l: (l.bd, l.kt))
    bn_cu = {ma for ma, _ in goc}

    # 1. Giờ chỉnh tay, rồi khám đã có. Người dùng đổi giờ hẹn khám thì phải xếp lại khám.
    thua, da_kham = [], set()

    def kham_con_dung(l):
        hen = bc.bn[l.ma_bn]['gio_kham']
        return hen is None or l.bd == hen or l.hen == gio(hen)

    for l in ung:
        if l.chinh_tay and (l.viec != KHAM or kham_con_dung(l)):
            if _giu_cho(so, l):
                if l.viec == KHAM:
                    da_kham.add(l.ma_bn)
            elif l.viec != KHAM:
                thua.append(l)
    for l in ung:
        if l.viec == KHAM and l.ma_bn not in da_kham and kham_con_dung(l) and _giu_cho(so, l):
            da_kham.add(l.ma_bn)
    can_kham = [m for m in bc.bn if m in bn_cu and bc.bn[m]['kham'] and m not in da_kham]

    # 2. Thủ thuật của các BN đã yên phần khám
    con_lai = [l for l in ung if l.viec != KHAM and not l.chinh_tay]
    for cuoi in (False, True):
        for l in con_lai:
            if l.cuoi == cuoi and l.ma_bn not in can_kham and not _giu_cho(so, l):
                thua.append(l)

    # 3. BN cũ cần xếp khám lại
    can_kham.sort(key=lambda m: (bc.bn[m]['gio_kham'] is None, bc.bn[m]['gio_kham'] or 0, bc.bn[m]['tao']))
    hong_kham = set()
    for m in can_kham:
        tts = _kham_bn_cu(so, m, goc.get((m, KHAM)), [l for l in con_lai if l.ma_bn == m], loi)
        if tts is None:
            hong_kham.add(m)
            continue
        for l in sorted(tts, key=lambda x: (not x.chinh_tay, x.cuoi, x.bd)):
            if not _giu_cho(so, l):
                thua.append(l)
    thua = [l for l in thua if l.ma_bn not in hong_kham]

    # 4. Dời các lượt không giữ được sang giờ gần giờ cũ nhất, trước khi xếp phần mới
    def nha_cuoi(ma):
        """Gỡ các lượt 'xếp cuối' của BN để nhường chỗ (trừ lượt chỉnh tay)."""
        ds = [o for o in so.theo_bn[ma] if o.cuoi and not o.chinh_tay]
        for o in ds:
            so.bo(o)
        return ds

    def bi_chan_boi_chinh_tay(ma):
        return any(o.cuoi and o.chinh_tay for o in so.theo_bn[ma])

    def bao_loi(l):
        ma_loi = 'hc' if bc.uu_tien(l) else 'thuong'
        if not l.cuoi and bi_chan_boi_chinh_tay(l.ma_bn):
            ma_loi = 'chinh_tay'
        loi.append((l.ma_bn, l.viec, ma_loi))

    thua_cuoi = [l for l in thua if l.cuoi]
    for l in sorted((x for x in thua if not x.cuoi), key=lambda x: x.bd):
        if _doi_cho(so, l, goc[l.khoa]):
            continue
        go = nha_cuoi(l.ma_bn)
        if _doi_cho(so, l, goc[l.khoa]):
            thua_cuoi += go
            continue
        for o in go:
            so.them(o)
        bao_loi(l)

    # 5. Thủ thuật vừa thêm cho BN cũ mà BN đã có lượt xếp cuối: chèn vào trước, bí quá mới dời lượt cuối
    them = [bc.tao_luot(m, v) for m in bc.bn if m in bn_cu and m not in hong_kham
            for v in _viec_can_lam(bc, m) if (m, v) not in goc]
    for l in them:
        l.thay_doi = "Mới"

    def dat_moi(l):
        for khung in bc.cac_khung(l):
            tu, den = so.gioi_han(l)
            r = so.tim_xuoi(l, tu, den, khung, bc.ung_vien(l))
            if r:
                l.bd, l.nv = r
                so.them(l)
                return True
        return False

    con = []
    for l in them:
        if l.cuoi or not any(o.cuoi for o in so.theo_bn[l.ma_bn]):
            con.append(l)
            continue
        if dat_moi(l):
            continue
        go = nha_cuoi(l.ma_bn)
        if dat_moi(l):
            thua_cuoi += go
            continue
        for o in go:
            so.them(o)
        bao_loi(l)

    def doi_luot_cuoi(ds):
        for l in sorted(ds, key=lambda x: x.bd):
            if not _doi_cho(so, l, goc[l.khoa]):
                bao_loi(l)

    # 6. BN mới và các thủ thuật thêm còn lại. Lượt cuối của BN cũ được chọn chỗ trước BN mới,
    #    trừ khi chính BN đó còn thủ thuật thường chưa xếp.
    con_thuong = {l.ma_bn for l in con if not l.cuoi}
    doi_luot_cuoi([l for l in thua_cuoi if l.ma_bn not in con_thuong])
    bn_moi = [m for m in bc.bn if m not in bn_cu]
    hong = _xep_kham_moi(so, [m for m in bn_moi if bc.bn[m]['kham']], loi)
    moi = [bc.tao_luot(m, v) for m in bn_moi if m not in hong for v in _viec_can_lam(bc, m)]
    # Thủ thuật thường thêm cho BN cũ: xếp nối sau lượt cuối, hết chỗ mới chèn vào khoảng trống
    tu = {l.khoa: max((o.kt + bc.nghi for o in so.theo_bn[l.ma_bn]), default=0)
          for l in con if not bc.uu_tien(l)}
    _xep_thu_thuat(so, [l for l in moi + con if not l.cuoi], loi, tu=tu)
    doi_luot_cuoi([l for l in thua_cuoi if l.ma_bn in con_thuong])
    _xep_thu_thuat(so, [l for l in moi + con if l.cuoi], loi)

    kq = so.tat_ca()
    for l in kq:
        if l.khoa not in goc:
            l.thay_doi, l.gio_cu = "Mới", ""
    return KetQua(kq, loi).dem_lai().ghi_hen(bc)


# ----------------------------------------------------------------------
# CHỈNH TAY, KIỂM TRA XUNG ĐỘT, GỢI Ý
# ----------------------------------------------------------------------
@dataclass
class GoiY:
    cu: Luot
    moi: object                     # Luot, hoặc None nếu không tìm được giờ phù hợp
    ly_do: str


def canh_bao_rieng(bc, l):
    """Cảnh báo của riêng một lượt (giờ làm việc, giờ ra viện), không liên quan lượt khác."""
    kq, b = [], bc.bn.get(l.ma_bn) or {}
    if l.nv not in bc.ds_bs + bc.ds_ktv:
        kq.append(f"{bc.nv_ten(l.nv)} không đi làm hôm nay")
    elif not nam_trong(bc.ca_tc.get(l.nv, ()), l.bd, l.kt):
        kq.append(f"ngoài giờ làm việc của {bc.nv_ten(l.nv)}")
    elif bc.uu_tien(l) and not nam_trong(bc.ca_hc.get(l.nv, ()), l.bd, l.kt):
        kq.append("thủ thuật ưu tiên nhưng nằm ngoài giờ hành chính")
    if b.get('gio_kham') is not None and l.bd < b['gio_kham']:
        kq.append(f"trước giờ khám đã hẹn {gio(b['gio_kham'])}")
    if b.get('gio_rv') is not None and l.kt > b['gio_rv']:
        kq.append(f"xong lúc {gio(l.kt)}, sau giờ ra viện {gio(b['gio_rv'])}")
    return kq


def kiem_tra(bc, luot):
    """Danh sách mô tả mọi xung đột (trùng BN, trùng nhân viên, quá số máy, sai thứ tự)."""
    so, kq = SoLich(bc), []
    for l in sorted(luot, key=lambda x: (x.bd, x.ma_bn, x.viec)):
        for ly_do, _ in so.ly_do(l):
            kq.append(f"**{l.ten_bn}** – {l.viec} lúc {gio(l.bd)}: {ly_do}")
        so.them(l)
    return kq


def de_xuat(bc, luot, ghim=None):
    """Tìm các lượt bị ảnh hưởng và giờ mới gợi ý cho chúng.

    `ghim`: lượt người dùng vừa chỉnh (thay cho lượt cùng khóa trong `luot`), không bao giờ bị dời.
    Trả về list[GoiY].
    """
    so, bi = SoLich(bc), []
    if ghim is not None:
        so.them(ghim)
    con = [replace(l) for l in luot if ghim is None or l.khoa != ghim.khoa]
    # Lượt không vướng `ghim` được giữ trước; lượt chỉnh tay trước đó cũng được ưu tiên giữ
    vuong = {id(l) for l in con if so.ly_do(l)}
    con.sort(key=lambda l: (id(l) in vuong, not l.chinh_tay, l.viec != KHAM, l.cuoi, l.bd))
    for l in con:
        ly = so.ly_do(l)
        if ly:
            bi.append((l, "; ".join(dict.fromkeys(x for x, _ in ly))))
        else:
            so.them(l)

    kq, cho = [], sorted(bi, key=lambda x: (x[0].viec != KHAM, x[0].cuoi, x[0].bd))
    while cho:
        l, ly_do = cho.pop(0)
        cu, l = l, replace(l)
        dat = _doi_cho(so, l, cu)
        if not dat and not l.cuoi and l.viec != KHAM:
            # Vướng lượt "xếp cuối" của chính BN: dời luôn lượt đó
            go = [o for o in so.theo_bn[l.ma_bn] if o.cuoi and o is not ghim]
            for o in go:
                so.bo(o)
            dat = bool(go) and _doi_cho(so, l, cu)
            if dat:
                cho += [(o, f"Phải xếp sau {l.viec} ({gio(l.bd)})") for o in go]
            else:
                for o in go:
                    so.them(o)
        kq.append(GoiY(cu, l if dat else None, ly_do))
    return kq
