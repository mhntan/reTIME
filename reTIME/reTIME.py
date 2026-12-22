import streamlit as st
import pandas as pd
import plotly.express as px
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import io
import os
import json
import re
import hashlib
import hmac
import time
import base64
import secrets
import threading
import unicodedata
from html import escape as html_escape
import streamlit.components.v1 as components
import xep_lich as xl
try:
    from PIL import Image as _PILImage
except Exception:
    _PILImage = None

# ==========================================
# THIẾT LẬP TRANG & LOGO TỪ logoreTIME.ico
# ==========================================
_APP_DIR = os.path.dirname(os.path.abspath(__file__))
_LOGO_ICO_PATH = os.path.join(_APP_DIR, "logoreTIME.ico")
_STATIC_ICON_192 = os.path.join(_APP_DIR, "static", "icon-192.png")

def _load_app_logo_assets():
    page_icon = ":material/schedule:"
    data_uri = ""
    if _PILImage is not None and os.path.exists(_LOGO_ICO_PATH):
        try:
            ico_img = _PILImage.open(_LOGO_ICO_PATH).convert("RGBA")
            page_icon = ico_img
            buf = io.BytesIO()
            ico_img.resize((96, 96), _PILImage.Resampling.LANCZOS).save(buf, format="PNG")
            data_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            pass
    return page_icon, data_uri

_PAGE_ICON, _LOGO_DATA_URI = _load_app_logo_assets()
st.set_page_config(layout="wide", page_title="reTIME — Tối ưu Lịch Lâm sàng", page_icon=_PAGE_ICON)

try:
    if os.path.exists(_STATIC_ICON_192):
        st.logo(_STATIC_ICON_192, icon_image=_STATIC_ICON_192)
    elif os.path.exists(_LOGO_ICO_PATH):
        st.logo(_LOGO_ICO_PATH)
except Exception:
    pass

components.html(r"""
<script>
(function() {
    const pWin = window.parent, pDoc = pWin.document;

    // 1. Enter chuyển sang ô kế tiếp
    if (!pDoc.getElementById('enter-to-tab-script')) {
        const script = pDoc.createElement('script');
        script.id = 'enter-to-tab-script';
        script.innerHTML = `
            document.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') {
                    const active = document.activeElement;
                    if (active && active.tagName === 'BUTTON') return;
                    if (active && active.getAttribute('autocomplete') === 'current-password') return;
                    if (active && active.tagName === 'INPUT' && active.getAttribute('role') !== 'combobox') {
                        e.preventDefault();
                        e.stopPropagation();
                        const elements = Array.from(document.querySelectorAll('input:not([disabled]), div[data-baseweb="select"] input, button:not([disabled])'));
                        const index = elements.indexOf(active);
                        if (index > -1 && index < elements.length - 1) {
                            elements[index + 1].focus();
                        }
                    }
                }
            }, true);
        `;
        pDoc.head.appendChild(script);
    }

    // 2. Cài đặt app. Trên Streamlit Cloud app nằm trong khung con, còn trình duyệt chỉ xét trang ngoài cùng khi cho cài,
    //    nên phần này chạy ở trang ngoài cùng (cùng tên miền).
    let ngoai = pWin;
    try { if (window.top.document) ngoai = window.top; } catch (e) {}
    const goc = (pWin.location.pathname.includes('/~/+/') || pWin.location.hostname.endsWith('.streamlit.app')) ? '/~/+/app/static' : '/app/static';

    function chayOTrangNgoai(goc) {
        const W = window, D = document, S = W.__retimeCaiDat = { moi: null, xong: false, docs: [], cho: null };
        function dat(the, chon, thuoc) {
            const cu = Array.from(D.head.querySelectorAll(the + chon)), el = cu.shift() || D.createElement(the);
            cu.forEach(x => x.remove());
            Object.entries(thuoc).forEach(([k, v]) => el.setAttribute(k, v));
            if (!el.parentNode) D.head.appendChild(el);
        }
        dat('link', '[rel="manifest"]', { rel: 'manifest', href: goc + '/manifest.json' });
        dat('link', '[rel="apple-touch-icon"]', { rel: 'apple-touch-icon', href: goc + '/apple-touch-icon.png', sizes: '180x180' });
        [['mobile-web-app-capable', 'yes'], ['apple-mobile-web-app-capable', 'yes'], ['apple-mobile-web-app-title', 'reTIME'],
         ['apple-mobile-web-app-status-bar-style', 'default'], ['theme-color', '#0284C7']].forEach(([n, c]) => dat('meta', '[name="' + n + '"]', { name: n, content: c }));

        const ua = navigator.userAgent, android = /android/i.test(ua);
        const ios = /iphone|ipad|ipod/i.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
        const trongApp = /zalo|fban|fbav|fb_iab|instagram|line\/|micromessenger|; wv\)/i.test(ua);
        const daMoRieng = () => S.xong || navigator.standalone === true || ['standalone', 'fullscreen', 'minimal-ui'].some(m => W.matchMedia('(display-mode: ' + m + ')').matches);

        function capNhatNut() {
            S.docs.forEach(d => { if (d.documentElement) d.documentElement.classList.toggle('retime-da-cai', daMoRieng()); });
        }
        W.addEventListener('beforeinstallprompt', e => {
            e.preventDefault();
            S.moi = e;
            if (S.cho) S.cho();
        });
        W.addEventListener('appinstalled', () => { S.xong = true; S.moi = null; dongBang(); capNhatNut(); });

        function hoiCai() {
            const e = S.moi;
            S.moi = null;                       // mỗi lời mời chỉ dùng được một lần, trình duyệt sẽ gửi lời mời mới
            dongBang();
            Promise.resolve(e.prompt()).catch(() => huongDan(S.docs[S.docs.length - 1]));
        }
        function dongBang() { S.cho = null; S.docs.forEach(d => { const b = d.getElementById('retime-cai-dat'); if (b) b.remove(); }); }

        function huongDan(d) {
            dongBang();
            let mo = '', buoc = [], nut = null;
            if (ios && trongApp) { mo = 'Trang đang mở bên trong một ứng dụng khác nên chưa cài được.'; buoc = ['Bấm nút menu của ứng dụng đó, chọn mở bằng Safari.', 'Trong Safari, bấm lại nút Cài đặt app.']; }
            else if (ios) { mo = 'iPhone và iPad không cho trang web tự cài, anh/chị làm giúp 2 bước:'; buoc = ['Bấm nút Chia sẻ (ô vuông có mũi tên lên) trên thanh công cụ của trình duyệt.', 'Chọn "Thêm vào MH chính", rồi bấm "Thêm".']; }
            else if (android && trongApp) { mo = 'Trang đang mở bên trong một ứng dụng khác nên chưa cài được. Hãy mở bằng Chrome rồi bấm lại nút Cài đặt app.'; nut = ['Mở bằng Chrome', () => { W.location.href = 'intent://' + location.host + '/#Intent;scheme=https;package=com.android.chrome;end'; }]; }
            else {
                mo = 'Trình duyệt chưa sẵn sàng cài. Giữ bảng này mở thêm khoảng nửa phút, khi sẵn sàng nút "Cài ngay" sẽ hiện ra.';
                buoc = ['Nếu đã cài reTIME trước đó, hãy mở từ biểu tượng trên màn hình chính.',
                        android ? 'Hoặc bấm menu ⋮ của trình duyệt, chọn "Thêm vào màn hình chính".' : 'Hoặc bấm biểu tượng cài đặt ở cuối thanh địa chỉ của Chrome, Edge. Firefox trên máy tính không hỗ trợ.'];
                S.cho = () => { them.textContent = 'Cài ngay'; them.style.display = ''; them.onclick = hoiCai; };
            }
            const tao = (the, css, chu) => { const e = d.createElement(the); e.style.cssText = css; if (chu) e.textContent = chu; return e; };
            const nen = tao('div', 'position:fixed;inset:0;background:rgba(15,23,42,.5);z-index:999999;display:flex;align-items:center;justify-content:center;padding:16px;');
            nen.id = 'retime-cai-dat';
            const hop = tao('div', "background:#fff;border-radius:14px;max-width:420px;width:100%;padding:22px 24px;box-shadow:0 20px 50px rgba(15,23,42,.25);font-family:'Be Vietnam Pro',sans-serif;color:#334155;font-size:.92rem;line-height:1.6;");
            hop.setAttribute('role', 'dialog'); hop.setAttribute('aria-modal', 'true'); hop.setAttribute('aria-label', 'Cài đặt reTIME');
            hop.append(tao('div', 'font-size:1.08rem;font-weight:700;color:#0F172A;margin-bottom:6px;', 'Cài đặt reTIME'), tao('div', '', mo));
            if (buoc.length) { const ol = tao(ios ? 'ol' : 'ul', 'margin:8px 0 0 20px;padding:0;'); buoc.forEach(b => ol.append(tao('li', '', b))); hop.append(ol); }
            const hang = tao('div', 'margin-top:16px;display:flex;justify-content:flex-end;gap:8px;'), kieu = 'border-radius:8px;padding:8px 18px;font:inherit;font-weight:600;cursor:pointer;';
            const them = tao('button', kieu + 'background:#0F766E;color:#fff;border:1px solid #0F766E;display:none;'), dong = tao('button', kieu + 'background:#fff;color:#334155;border:1px solid #CBD5E1;', 'Đóng');
            if (nut) { them.textContent = nut[0]; them.onclick = nut[1]; them.style.display = ''; }
            dong.onclick = dongBang;
            nen.onclick = e => { if (e.target === nen) dongBang(); };
            hang.append(dong, them); hop.append(hang); nen.append(hop); d.body.append(nen); dong.focus();
            if (S.moi && S.cho) S.cho();
        }

        function bam(d, nut) {
            if (S.moi) return hoiCai();
            if (ios || trongApp || S.dangCho) return S.dangCho || huongDan(d);
            // Lời mời có thể tới trễ vài trăm mili giây; quá 3 giây thì trình duyệt có thể không còn coi là do người dùng bấm
            const nhan = nut.querySelector('.nut-chu') || nut, chu = nhan.textContent;
            S.dangCho = true; nhan.textContent = 'Đang chuẩn bị...';
            const het = () => { clearTimeout(hen); S.cho = null; S.dangCho = false; nhan.textContent = chu; };
            const hen = setTimeout(() => { het(); huongDan(d); }, 3000);
            S.cho = () => { het(); hoiCai(); };
        }
        S.gan = d => {
            S.docs = S.docs.filter(x => x !== d && x.defaultView);
            S.docs.push(d);
            if (!d.__retimeCaiDat) {
                d.__retimeCaiDat = true;
                d.addEventListener('click', e => { const n = e.target.closest && e.target.closest('#retime-install-btn'); if (n) { e.preventDefault(); bam(d, n); } });
            }
            capNhatNut();
        };
    }

    if (!ngoai.__retimeCaiDat) {
        const s = ngoai.document.createElement('script');
        s.textContent = '(' + chayOTrangNgoai.toString() + ')(' + JSON.stringify(goc) + ');';
        ngoai.document.head.appendChild(s);
    }
    ngoai.__retimeCaiDat.gan(pDoc);
})();
</script>
""", height=0, width=0)

st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
<style>
    :root {
        --bg-canvas: #F8FAFC;
        --bg-surface: #FFFFFF;
        --bg-subtle: #F1F5F9;
        --primary-600: #0284C7;
        --teal-600: #0D9488;
        --emerald-600: #059669;
        --amber-600: #D97706;
        --rose-600: #E11D48;
        --indigo-600: #4F46E5;
        --text-main: #0F172A;
        --text-muted: #475569;
        --border-soft: #E2E8F0;
    }

    html, body, [class*="css"], .stApp {
        font-family: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, sans-serif !important;
        color: var(--text-main);
    }

    .stApp {
        background-color: var(--bg-canvas) !important;
    }

    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1440px;
    }

    /* Icon Material Symbols trong các khối HTML (phông do Streamlit nạp sẵn) */
    .ms {
        font-family: 'Material Symbols Rounded' !important;
        font-weight: 400; font-size: 1.3em; line-height: 1; letter-spacing: normal; text-transform: none; white-space: nowrap;
        display: inline-block; vertical-align: -0.22em; user-select: none; -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga';
    }

    /* Hero Header */
    .st-key-hero {
        background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 60%, #ECFEFF 100%);
        border: 1px solid #BAE6FD;
        border-radius: 16px;
        padding: 20px 26px;
        margin-bottom: 18px;
        box-shadow: 0 4px 16px rgba(2, 132, 199, 0.08);
    }
    .retime-brand {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: clamp(1.75rem, 2.6vw, 2.35rem);
        font-weight: 800;
        letter-spacing: -0.025em;
        line-height: 1.15;
        margin: 0;
    }
    .retime-sub {
        color: var(--text-muted);
        font-size: 0.92rem;
        font-weight: 500;
        margin-top: 4px;
    }
    .hero-badges { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .st-key-hero [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
    .st-key-hero_phai { gap: 8px !important; }
    div.st-key-hero_phai button[kind] { border-radius: 999px !important; min-height: 38px !important; height: 38px; padding: 0 14px !important; border-width: 1px !important; }
    div.st-key-tk_nut button[kind] { padding-left: 6px !important; }
    .st-key-tk_nut button::before { content: var(--chu-dau); width: 28px; height: 28px; margin-right: 8px; border-radius: 50%; flex-shrink: 0;
        display: inline-flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; color: #FFFFFF; background: #0F766E center / cover no-repeat; }
    div.st-key-tk_thoat button[kind] { width: 38px; padding: 0 !important; }
    .st-key-tk_thoat button p { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    .st-key-tk_thoat button:hover { border-color: #E11D48 !important; color: #BE123C !important; background-color: #FFF1F2 !important; }
    .st-key-hero h1.retime-brand { font-size: clamp(1.4rem, 2.2vw, 2rem) !important; padding: 0 !important; }
    .st-key-tk_khung button[kind="primaryFormSubmit"] { background: #0F766E !important; border-color: #0F766E !important; color: #FFFFFF !important; border-radius: 10px !important; }
    .st-key-tk_khung button[kind="primaryFormSubmit"]:hover { background: #115E59 !important; }
    .st-key-tk_khung { width: min(380px, 84vw); }
    .tk-dau { display: flex; align-items: center; gap: 12px; }
    .tk-anh { width: 52px; height: 52px; border-radius: 50%; flex-shrink: 0; display: flex; align-items: center; justify-content: center;
        font-size: 1.3rem; font-weight: 700; color: #FFFFFF; background: #0F766E center / cover no-repeat; }
    .tk-ten { font-weight: 700; color: #0F172A; line-height: 1.35; overflow-wrap: anywhere; }
    .tk-phu { font-size: 0.82rem; color: #475569; }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        height: 38px;
        padding: 0 14px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        border: 1px solid var(--border-soft);
        background: #FFFFFF;
        color: var(--text-main);
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .pill-online { background: #ECFDF5; color: #065F46; border-color: #A7F3D0; }
    .pill-offline { background: #FFFBEB; color: #92400E; border-color: #FDE68A; }
    .cham { width: 8px; height: 8px; border-radius: 50%; background: currentColor; }

    /* Hero Logo & Install App Button */
    .retime-hero-left {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .retime-hero-logo {
        width: 48px;
        height: 48px;
        border-radius: 12px;
        object-fit: contain;
        flex-shrink: 0;
        background: #FFFFFF;
        padding: 3px;
        border: 1px solid #BAE6FD;
        box-shadow: 0 3px 10px rgba(2, 132, 199, 0.14);
    }
    .retime-install-btn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        height: 38px;
        padding: 0 16px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
        color: #FFFFFF !important;
        background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%);
        border: 1px solid #0369A1;
        box-shadow: 0 2px 8px rgba(2, 132, 199, 0.28);
        cursor: pointer;
        text-decoration: none !important;
        transition: transform 0.14s ease, box-shadow 0.14s ease, background 0.14s ease;
    }
    .retime-install-btn:hover {
        transform: translateY(-1px);
        background: linear-gradient(135deg, #0369A1 0%, #075985 100%);
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.36);
    }
    .retime-da-cai #retime-install-btn { display: none !important; }
    @media all and (display-mode: standalone), (display-mode: fullscreen), (display-mode: minimal-ui) {
        #retime-install-btn {
            display: none !important;
        }
    }
    .sidebar-brand-box {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 8px 10px;
        margin-bottom: 10px;
        border-radius: 12px;
        background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 100%);
        border: 1px solid #BAE6FD;
    }
    .sidebar-brand-logo {
        width: 34px;
        height: 34px;
        border-radius: 8px;
        object-fit: contain;
        flex-shrink: 0;
    }
    .sidebar-brand-title {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.15rem;
        font-weight: 800;
        line-height: 1.1;
    }
    .sidebar-brand-sub {
        font-size: 0.72rem;
        color: #64748B;
        font-weight: 500;
    }

    /* KPI Summary Cards */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin: 12px 0 22px 0;
    }
    @media (max-width: 1024px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 640px) {
        .kpi-grid { grid-template-columns: 1fr; }
    }
    .kpi-card {
        background: var(--bg-surface);
        border: 1px solid var(--border-soft);
        border-radius: 14px;
        padding: 14px 18px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .kpi-card:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(15, 23, 42, 0.07);
    }
    .kpi-blue { border-top: 3px solid #0284C7; }
    .kpi-teal { border-top: 3px solid #0D9488; }
    .kpi-amber { border-top: 3px solid #D97706; }
    .kpi-indigo { border-top: 3px solid #4F46E5; }
    .kpi-blue .kpi-label .ms { color: #0284C7; }
    .kpi-teal .kpi-label .ms { color: #0D9488; }
    .kpi-amber .kpi-label .ms { color: #D97706; }
    .kpi-indigo .kpi-label .ms { color: #4F46E5; }
    .kpi-label {
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.5rem;
        font-weight: 800;
        color: var(--text-main);
        font-variant-numeric: tabular-nums;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: var(--text-muted);
        margin-top: 5px;
        font-weight: 500;
    }

    /* Section Headers (inside unified block card) */
    .sec-block-head {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 4px 2px 12px 2px;
        border-bottom: 1px solid #F1F5F9;
        margin-bottom: 12px;
    }
    .sec-num {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 32px;
        height: 28px;
        padding: 0 9px;
        border-radius: 8px;
        font-size: 0.78rem;
        font-weight: 800;
        color: #FFFFFF;
        font-variant-numeric: tabular-nums;
    }
    .sec-title {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.08rem;
        font-weight: 800;
        color: var(--text-main);
        letter-spacing: -0.01em;
        margin: 0;
    }
    .sec-tag {
        margin-left: auto;
        font-size: 0.76rem;
        font-weight: 600;
        padding: 4px 11px;
        border-radius: 999px;
        background: var(--bg-subtle);
        color: var(--text-muted);
    }

    /* Buttons */
    button[kind="primary"] {
        background: linear-gradient(135deg, #059669 0%, #047857 100%) !important;
        border-color: #047857 !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 6px rgba(5, 150, 105, 0.25) !important;
    }
    button[kind="primary"]:hover {
        background: linear-gradient(135deg, #047857 0%, #065F46 100%) !important;
        border-color: #065F46 !important;
    }
    button[kind="secondary"] {
        background-color: #FFFFFF !important;
        border: 1.5px solid #CBD5E1 !important;
        color: #1E293B !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
    }
    button[kind="secondary"]:hover {
        border-color: #0284C7 !important;
        color: #0284C7 !important;
        background-color: #F0F9FF !important;
    }

    /* Elevated containers & unified section cards (viền màu trên đầu khối như KPI card) */
    div[data-testid="stVerticalBlock"][class*="st-key-sec_block_"] {
        background-color: #FFFFFF !important;
        border-radius: 14px !important;
        border: 1px solid #E2E8F0 !important;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05) !important;
        padding: 18px 22px !important;
        margin-bottom: 16px !important;
    }
    div.st-key-sec_block_admin[data-testid="stVerticalBlock"],
    div.st-key-sec_block_admin {
        border-top: 4px solid #4F46E5 !important;
    }
    div.st-key-sec_block_01[data-testid="stVerticalBlock"],
    div.st-key-sec_block_01 {
        border-top: 4px solid #0284C7 !important;
    }
    div.st-key-sec_block_02[data-testid="stVerticalBlock"],
    div.st-key-sec_block_02 {
        border-top: 4px solid #D97706 !important;
    }
    div.st-key-sec_block_03[data-testid="stVerticalBlock"],
    div.st-key-sec_block_03 {
        border-top: 4px solid #059669 !important;
    }
    div.st-key-sec_block_04[data-testid="stVerticalBlock"],
    div.st-key-sec_block_04 {
        border-top: 4px solid #7C3AED !important;
    }
    div.st-key-sec_block_05[data-testid="stVerticalBlock"],
    div.st-key-sec_block_05 {
        border-top: 4px solid #0D9488 !important;
    }

    div.st-key-sec_block_edit[data-testid="stVerticalBlock"] { border-top: 4px solid #DB2777 !important; }
    div.st-key-sec_block_06[data-testid="stVerticalBlock"] { border-top: 4px solid #475569 !important; }
    div.st-key-sec_block_07[data-testid="stVerticalBlock"] { border-top: 4px solid #0D9488 !important; }
    button[kind="primary"]:disabled, button[kind="secondary"]:disabled { opacity: 0.45 !important; cursor: not-allowed !important; }

    /* Hai ô công cụ đầu trang: chọn ngày và làm mới, cùng một khuôn */
    .st-key-o_ngay, .st-key-o_lam_moi {
        background: #FFFFFF;
        padding: 12px 16px 14px !important;
        border-radius: 12px;
        border: 1px solid #BAE6FD;
        box-shadow: 0 2px 8px rgba(2, 132, 199, 0.08);
        gap: 6px !important;
    }
    .st-key-o_ngay label { display: none !important; }
    .o-ten { font-size: 0.95rem; font-weight: 700; color: #0369A1; line-height: 1.4; }
    .st-key-o_ngay [data-testid="stMarkdownContainer"], .st-key-o_lam_moi [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
    .st-key-o_ngay div[data-baseweb="input"] { height: 44px !important; border: 1px solid #CBD5E1 !important; border-radius: 10px !important; background: #FFFFFF !important; }
    .st-key-o_ngay div[data-baseweb="input"]:focus-within { border-color: #0284C7 !important; }
    .st-key-o_ngay div[data-baseweb="input"] > div { background: transparent !important; }
    .st-key-o_ngay input { font-size: 1.05rem !important; font-weight: 600 !important; color: #0F172A !important; background: transparent !important; font-variant-numeric: tabular-nums; }
    .st-key-o_lam_moi button[kind="secondary"] { height: 44px; min-height: 44px; border: 1px solid #CBD5E1 !important; font-weight: 600 !important; }

    /* Tabs */
    button[data-baseweb="tab"] {
        font-weight: 600 !important;
        border-radius: 8px 8px 0 0 !important;
    }

    /* Footer */
    .retime-footer {
        text-align: center;
        font-size: 0.95rem;
        font-weight: 700;
        margin-top: 32px;
        padding: 16px;
        border-top: 1px solid #E2E8F0;
        color: #475569;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# HẰNG SỐ & HÀM TIỆN ÍCH CỐT LÕI
# ==========================================
ADMIN_CONFIG_FILE = "admin_config.json"
TAI_KHOAN_FILE = "tai_khoan.json"
NHAT_KY_FILE = "nhat_ky.jsonl"
THANG_GIU_THONG_KE = 24     # số liệu thống kê không có tên BN nên giữ lâu hơn
DATA_RETENTION_DAYS = 30  # số ngày giữ dữ liệu; giảm số này sẽ xóa vĩnh viễn dữ liệu cũ hơn ở lần mở app kế tiếp
GIO_VN = timezone(timedelta(hours=7))
WEEKDAY_VN = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]
NS_COLS = ['Di_Lam', 'Ma_Nhan_Vien', 'Ten_Nhan_Vien', 'Ca_Lam_Viec', 'Gio_Bat_Dau', 'Gio_Tan_Ca', 'Tang_Ca', 'Gio_Tang_Ca', 'Ghi_Chu']
THONGSO_COLS = ['Ma_Thu_Thuat', 'Ten_Thu_Thuat', 'Thoi_Gian_Thao_Tac_Phut', 'Thoi_Gian_Cho_Phut', 'Nguoi_Phu_Trach', 'Yeu_Cau_May_Moc', 'Ghi_Chu', 'Xep_Cuoi']
MAY_COLS = ['Ten_May', 'Thu_Thuat', 'Phu_Trach', 'Thoi_Gian', 'So_Luong_Mac_Dinh', 'So_Luong', 'Ghi_Chu']

DEFAULT_RULES = {
    "tg_kham_phut": 5,
    "tg_cho_sau_kham_phut": 6,
    "tg_nghi_giua_2_bn_phut": 2,
    "lunch_start": "11:00",
    "lunch_end": "13:00",
    "ca_sang_start": "07:10",
    "ca_sang_end": "11:00",
    "ca_chieu_start": "13:00",
    "ca_chieu_end": "17:00",
    "ca_ngay_start": "07:10",
    "ca_ngay_end": "17:00",
    "default_ot": "11:00-12:00, 17:00-18:00",
}

DEFAULT_MACHINE_CAPS = {
    'Máy điện xung': 4,
    'Máy từ trường': 2,
    'Máy xoa bóp': 4,
    'Máy kéo dãn': 1,
    'Máy kéo': 1,
    'Máy siêu âm': 2,
    'Máy Laser': 1,
    'Máy xung kích': 1,
    'Máy hồng ngoại': 3,
    'Máy Laser NM': 2,
    'Máy Parafin': 2,
    'Máy sóng ngắn': 1,
}

DEFAULT_THONGSO_ROWS = [
    {'Ma_Thu_Thuat': 'TT01', 'Ten_Thu_Thuat': 'Điều trị bằng các dòng điện xung', 'Thoi_Gian_Thao_Tac_Phut': 2, 'Thoi_Gian_Cho_Phut': 13, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy điện xung', 'Ghi_Chu': 'Máy điện xung', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT02', 'Ten_Thu_Thuat': 'Điều trị bằng từ trường', 'Thoi_Gian_Thao_Tac_Phut': 2, 'Thoi_Gian_Cho_Phut': 13, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy từ trường', 'Ghi_Chu': 'Máy từ trường', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT03', 'Ten_Thu_Thuat': 'Kỹ thuật xoa bóp bằng máy', 'Thoi_Gian_Thao_Tac_Phut': 2, 'Thoi_Gian_Cho_Phut': 18, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy xoa bóp', 'Ghi_Chu': 'Máy xoa bóp', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT04', 'Ten_Thu_Thuat': 'Kéo nắn cột sống thắt lưng', 'Thoi_Gian_Thao_Tac_Phut': 2, 'Thoi_Gian_Cho_Phut': 13, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy kéo dãn', 'Ghi_Chu': 'Máy kéo', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT17', 'Ten_Thu_Thuat': 'Kéo nắn cột sống cổ', 'Thoi_Gian_Thao_Tac_Phut': 2, 'Thoi_Gian_Cho_Phut': 13, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy kéo dãn', 'Ghi_Chu': 'Máy kéo', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT05', 'Ten_Thu_Thuat': 'Điều trị bằng siêu âm', 'Thoi_Gian_Thao_Tac_Phut': 15, 'Thoi_Gian_Cho_Phut': 0, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy siêu âm', 'Ghi_Chu': 'Máy siêu âm', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT06', 'Ten_Thu_Thuat': 'Điều trị bằng laser công suất thấp', 'Thoi_Gian_Thao_Tac_Phut': 6, 'Thoi_Gian_Cho_Phut': 0, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy Laser', 'Ghi_Chu': 'Máy laser', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT07', 'Ten_Thu_Thuat': 'Xung kích', 'Thoi_Gian_Thao_Tac_Phut': 2, 'Thoi_Gian_Cho_Phut': 0, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy xung kích', 'Ghi_Chu': 'Máy xung kích', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT08', 'Ten_Thu_Thuat': 'Kỹ thuật xoa bóp vùng', 'Thoi_Gian_Thao_Tac_Phut': 15, 'Thoi_Gian_Cho_Phut': 0, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Không', 'Ghi_Chu': 'Không dùng máy', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT09', 'Ten_Thu_Thuat': 'Kỹ thuật xoa bóp toàn thân', 'Thoi_Gian_Thao_Tac_Phut': 30, 'Thoi_Gian_Cho_Phut': 0, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Không', 'Ghi_Chu': 'Không dùng máy', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT10', 'Ten_Thu_Thuat': 'Điện châm [Kim ngắn]', 'Thoi_Gian_Thao_Tac_Phut': 5, 'Thoi_Gian_Cho_Phut': 25, 'Nguoi_Phu_Trach': 'BS', 'Yeu_Cau_May_Moc': 'Không', 'Ghi_Chu': 'Không dùng máy', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT11', 'Ten_Thu_Thuat': 'Thuỷ châm', 'Thoi_Gian_Thao_Tac_Phut': 10, 'Thoi_Gian_Cho_Phut': 20, 'Nguoi_Phu_Trach': 'BS', 'Yeu_Cau_May_Moc': 'Không', 'Ghi_Chu': 'Xếp sau các thủ thuật khác', 'Xep_Cuoi': True},
    {'Ma_Thu_Thuat': 'TT12', 'Ten_Thu_Thuat': 'Điều trị bằng hồng ngoại', 'Thoi_Gian_Thao_Tac_Phut': 5, 'Thoi_Gian_Cho_Phut': 10, 'Nguoi_Phu_Trach': 'BS', 'Yeu_Cau_May_Moc': 'Máy hồng ngoại', 'Ghi_Chu': 'Máy hồng ngoại', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT13', 'Ten_Thu_Thuat': 'Điều trị bằng laser công suất thấp nội mạch', 'Thoi_Gian_Thao_Tac_Phut': 5, 'Thoi_Gian_Cho_Phut': 25, 'Nguoi_Phu_Trach': 'BS', 'Yeu_Cau_May_Moc': 'Máy Laser NM', 'Ghi_Chu': 'Máy Laser NM', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT14', 'Ten_Thu_Thuat': 'Bấm huyệt', 'Thoi_Gian_Thao_Tac_Phut': 30, 'Thoi_Gian_Cho_Phut': 0, 'Nguoi_Phu_Trach': 'BS', 'Yeu_Cau_May_Moc': 'Không', 'Ghi_Chu': 'Không dùng máy', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT15', 'Ten_Thu_Thuat': 'Parafin', 'Thoi_Gian_Thao_Tac_Phut': 5, 'Thoi_Gian_Cho_Phut': 15, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy Parafin', 'Ghi_Chu': 'Máy Parafin', 'Xep_Cuoi': False},
    {'Ma_Thu_Thuat': 'TT16', 'Ten_Thu_Thuat': 'Sóng ngắn', 'Thoi_Gian_Thao_Tac_Phut': 5, 'Thoi_Gian_Cho_Phut': 10, 'Nguoi_Phu_Trach': 'KTV', 'Yeu_Cau_May_Moc': 'Máy sóng ngắn', 'Ghi_Chu': 'Máy sóng ngắn', 'Xep_Cuoi': False},
]

LEGACY_TT_ALIASES = {
    'dienxung': 'Điều trị bằng các dòng điện xung',
    'dieutribangcacdongdienxung': 'Điều trị bằng các dòng điện xung',
    'tutruong': 'Điều trị bằng từ trường',
    'xoabopmay': 'Kỹ thuật xoa bóp bằng máy',
    'keodan': 'Kéo nắn cột sống thắt lưng',
    'keodancotsong': 'Kéo nắn cột sống thắt lưng',
    'keonancotsongthatlung': 'Kéo nắn cột sống thắt lưng',
    'keonancotsongco': 'Kéo nắn cột sống cổ',
    'sieuamdieutri': 'Điều trị bằng siêu âm',
    'lasercst': 'Điều trị bằng laser công suất thấp',
    'lasercongsuatthap': 'Điều trị bằng laser công suất thấp',
    'xungkich': 'Xung kích',
    'xoabopvung': 'Kỹ thuật xoa bóp vùng',
    'xoaboptoanthan': 'Kỹ thuật xoa bóp toàn thân',
    'diencham': 'Điện châm [Kim ngắn]',
    'dienchamkimngan': 'Điện châm [Kim ngắn]',
    'thuycham': 'Thuỷ châm',
    'hongngoai': 'Điều trị bằng hồng ngoại',
    'lasernoimach': 'Điều trị bằng laser công suất thấp nội mạch',
    'bamhuyet': 'Bấm huyệt',
    'parafin': 'Parafin',
    'songngan': 'Sóng ngắn',
}

def now_vn():
    """Giờ Việt Nam, kể cả khi app chạy trên máy chủ đặt múi giờ khác."""
    return datetime.now(GIO_VN).replace(tzinfo=None)

def ghi_file(path, noi_dung):
    """Ghi qua file tạm rồi đổi tên, để phiên khác không đọc phải file đang ghi dở."""
    tam = f"{path}.{secrets.token_hex(4)}.tmp"
    with open(tam, 'w', encoding='utf-8', newline='') as f: f.write(noi_dung)
    os.replace(tam, path)

@st.cache_resource
def khoa_ghi():
    """Khóa dùng chung giữa mọi phiên khi đọc-sửa-ghi file tài khoản và nhật ký."""
    return threading.RLock()

def cleanup_old_files():
    limit_date = now_vn().date() - timedelta(days=DATA_RETENTION_DAYS)
    for f in os.listdir():
        m = re.fullmatch(r'(?:ns|bn|sched|may)_(\d{4}-\d{2}-\d{2})\.(?:csv|json)', f)
        try:
            if m and datetime.strptime(m.group(1), "%Y-%m-%d").date() < limit_date: os.remove(f)
        except (OSError, ValueError): pass
cleanup_old_files()

def to_bool(v, default=True):
    if isinstance(v, bool): return v
    if v is None: return default
    try:
        if pd.isna(v): return default
    except (TypeError, ValueError): pass
    s = str(v).strip().lower()
    if s in ('true', '1', '1.0', 'có', 'co', 'x', 'yes', 'y', '✔', '✓', '✅'): return True
    if s in ('false', '0', '0.0', 'không', 'khong', 'no', 'n', '✘', '✗', '❌'): return False
    return default

def clean_str(v):
    if v is None: return ""
    try:
        if pd.isna(v): return ""
    except (TypeError, ValueError): pass
    s = str(v).strip()
    return "" if s.lower() in ('nan', 'none', 'nat') else s

def safe_excel_cell(v):
    s = clean_str(v)
    if s and s[0] in ('=', '+', '@', '\t', '\r'):
        return "'" + s
    if s.startswith('-') and len(s) > 1 and not s[1:].replace('.', '', 1).isdigit():
        return "'" + s
    return s

def norm_key(s):
    s = unicodedata.normalize('NFD', clean_str(s).replace('đ', 'd').replace('Đ', 'D'))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', s.lower())

def gen_ma_bn(existing_codes):
    prefix = f"BN{now_vn().strftime('%d%m')}-"
    n = 1
    while f"{prefix}{n:02d}" in existing_codes: n += 1
    return f"{prefix}{n:02d}"

def parse_time_input(time_str):
    if hasattr(time_str, 'strftime') and not isinstance(time_str, str):
        try: return time_str.strftime("%H:%M")
        except: return ""
    if pd.isna(time_str): return ""
    time_str = str(time_str).strip().replace(';', ':')
    m = re.fullmatch(r'(\d{1,2})\s*(?:h|g|giờ)\s*(\d{2})?', time_str, flags=re.I)      # 8h30, 8h, 8 giờ 30
    if m: time_str = f"{m.group(1)}:{m.group(2) or '00'}"
    if not time_str or time_str.lower() in ['nan', 'none']: return ""
    if re.match(r'^\d{4}$', time_str): time_str = f"{time_str[:2]}:{time_str[2:]}"
    elif re.match(r'^\d{3}$', time_str): time_str = f"0{time_str[0]}:{time_str[1:]}"
    elif re.match(r'^\d{1,2}:\d{2}:\d{2}$', time_str): time_str = time_str[:-3]
    try:
        return datetime.strptime(time_str, "%H:%M").strftime("%H:%M")
    except:
        return ""

def gio_sai(v):
    """True nếu có nhập giờ nhưng không đọc được."""
    return bool(clean_str(v)) and not parse_time_input(v)

LOI_GIO = "Giờ chưa hợp lệ. Vui lòng nhập dạng 08:30 hoặc 8h30."

def chu_md(s):
    """Tên do người dùng nhập không được thành ảnh hay liên kết khi hiện bằng Markdown."""
    return str(s).replace('\\', '\\\\').replace('[', '\\[')

def parse_time_ranges(s):
    out = []
    for part in re.split(r'[,;\n]+', clean_str(s)):
        part = part.strip()
        if not part: continue
        m = re.split(r'\s*(?:-|–|—|đến|den|to)\s*', part, maxsplit=1, flags=re.I)
        if len(m) != 2: continue
        a, b = parse_time_input(m[0]), parse_time_input(m[1])
        if a and b and a < b: out.append((a, b))
    return out

def format_time_ranges(ranges):
    return ", ".join(f"{a}-{b}" for a, b in ranges)

def ic(ten):
    """Icon Material Symbols cho khối HTML; trong nhãn và Markdown thì dùng cú pháp :material/...: của Streamlit."""
    return f"<span class='ms notranslate' translate='no' aria-hidden='true'>{ten}</span>"

def section_header(num_str, title, tag="", color="#0284C7", accent="blue"):
    num_esc = ic(num_str[1:]) if num_str.startswith(':') else html_escape(num_str, quote=True)      # ':edit' là tên icon
    title_esc = html_escape(str(title), quote=True)
    tag_esc = html_escape(str(tag), quote=True)
    accent_esc = html_escape(str(accent), quote=True)
    tag_html = f"<span class='sec-tag'>{tag_esc}</span>" if tag else ""
    st.markdown(f"""
        <div class='sec-block-head sec-accent-{accent_esc}'>
            <span class='sec-num' style='background: {color};'>{num_esc}</span>
            <h3 class='sec-title'>{title_esc}</h3>
            {tag_html}
        </div>
    """, unsafe_allow_html=True)

# ==========================================
# KHO DỮ LIỆU: NEON (POSTGRES), FILE TRÊN MÁY CHỦ LÀ BẢN ĐỆM
# ==========================================
def bi_mat(*duong):
    try:
        d = st.secrets
        for k in duong: d = d[k]
        return clean_str(d)
    except Exception: return ""

NEON_URL = bi_mat("connections", "neon", "url")
CO_SHEET = bool(bi_mat("connections", "gsheets", "spreadsheet"))      # chỉ còn dùng để chép dữ liệu cũ và sao lưu hằng ngày
LOAI_NGAY = ('ns', 'may', 'bn', 'sched')
DUOI_FILE = {'ns': 'csv', 'may': 'csv', 'bn': 'json', 'sched': 'json', 'tk': 'json'}

def han_luu(so_ngay=DATA_RETENTION_DAYS):
    return (now_vn().date() - timedelta(days=so_ngay)).strftime("%Y-%m-%d")

def doc_json_file(path, mac_dinh=None):
    try:
        with open(path, 'r', encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return mac_dinh

def mo_sheet():
    from streamlit_gsheets import GSheetsConnection
    return st.connection("gsheets", type=GSheetsConnection)

def doc_sheet(ten):
    """(trạng thái, df): 'ok', 'trong' (chưa có trang tính), 'loi' (đọc hỏng, không được coi là trống)."""
    try:
        df = mo_sheet().read(worksheet=ten, ttl=0)
        return ('trong', None) if df is None or df.empty else ('ok', df)
    except Exception as e:
        return ('trong' if type(e).__name__ == 'WorksheetNotFound' else 'loi'), None

def tai_khoan_ban_dau(cau_hinh, tk_cu=None):
    """Bảng tài khoản đầu tiên: giữ tài khoản admin trong cấu hình cũ và các tài khoản người dùng đã có."""
    c = cau_hinh or {}
    ma = clean_str(c.get('admin_password_hash'))
    return {'users': (tk_cu or {}).get('users', {}), 'admin': {
        'tk': clean_str(c.get('admin_user')) or 'admin', 'ten': 'Quản trị viên', 'phien': secrets.token_hex(4),
        'mat_khau': "sha256$" + (ma or "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9"),
        'mac_dinh': bool(c.get('is_default_pw', True)) if ma else True}}

@st.cache_resource(show_spinner="Đang mở kho dữ liệu...")
def mo_kho(url):
    from kho_neon import KhoNeon, chuyen_tu_sheet
    kho = KhoNeon(url)
    cu_file = doc_json_file(os.path.join(_APP_DIR, ADMIN_CONFIG_FILE))
    if CO_SHEET: chuyen_tu_sheet(kho, doc_sheet, han_luu(), lambda cu, tk: tai_khoan_ban_dau(cu or cu_file, tk))
    elif kho.doc_cau_hinh('tai_khoan') is None:
        kho.luu_cau_hinh('tai_khoan', tai_khoan_ban_dau(cu_file))
        kho.luu_cau_hinh('da_chuyen', {})
    return kho

def dung_app(tieu_de, noi_dung):
    st.error(f"**{tieu_de}**\n\n{noi_dung}")
    st.button(":material/sync: Thử lại")
    st.stop()

KHO = None
if NEON_URL:
    try: KHO = mo_kho(NEON_URL)
    except Exception as _e:
        print("Lỗi mở kho Neon:", type(_e).__name__)      # không in chi tiết vì có thể chứa địa chỉ kết nối
        dung_app("Chưa mở được kho dữ liệu", (f"{_e}. " if isinstance(_e, RuntimeError) else "Không kết nối được máy chủ Neon. ") + "Dữ liệu không bị ảnh hưởng, vui lòng thử lại sau ít phút.")
elif CO_SHEET:
    dung_app("App chưa được nối với Neon", "Quản trị viên cần thêm `[connections.neon]` với `url` vào phần Secrets của app.")

@st.cache_resource
def bo_dem():
    """Dùng chung giữa mọi phiên: tài khoản, nhật ký, số lần đăng nhập sai, việc chưa đồng bộ được."""
    return {'tk': None, 'tk_luc': 0.0, 'nk': [], 'nk_luc': 0.0, 'sai': {}, 'cho_luc': 0.0,
            'cho': {tuple(v) for v in doc_json_file('cho_dong_bo.json', [])}}

def mtime(path):
    try: return os.path.getmtime(path)
    except OSError: return 0.0

def file_ngay(loai, ngay):
    return f"{loai}_{ngay}.{DUOI_FILE[loai]}"

def _day_len(viec):
    """Đẩy nội dung file đệm lên Neon. viec: ('ngay', loại, ngày) hoặc ('nk',)."""
    if viec[0] == 'nk':
        KHO.them_nhat_ky(doc_nk_file())
        return
    _, loai, ngay = viec
    try:
        with open(file_ngay(loai, ngay), 'r', encoding='utf-8', newline='') as f: nd = f.read()
    except FileNotFoundError:
        KHO.xoa_ngay(loai, ngay)
        return
    KHO.luu_ngay(loai, ngay, nd, len(json.loads(nd)) if loai == 'bn' else 0, ten_nguoi_dung())

def dong_bo(viec):
    if not KHO: return
    b, cu = bo_dem(), set(bo_dem()['cho'])
    try:
        _day_len(viec)
        b['cho'].discard(viec)
    except Exception as e:
        print("Chưa đồng bộ được lên Neon:", viec, type(e).__name__)
        b['cho'].add(viec); b['cho_luc'] = time.time()
    if b['cho'] != cu: ghi_file('cho_dong_bo.json', json.dumps(sorted(b['cho'])))

def luu_file_ngay(loai, ngay, noi_dung):
    """Lưu một loại dữ liệu của ngày; noi_dung=None là xóa."""
    with khoa_ghi():
        if noi_dung is not None: ghi_file(file_ngay(loai, ngay), noi_dung)
        elif os.path.exists(file_ngay(loai, ngay)): os.remove(file_ngay(loai, ngay))
        if loai in LOAI_NGAY: st.session_state.setdefault('moc_file', {})[loai] = mtime(file_ngay(loai, ngay))
        dong_bo(('ngay', loai, ngay))

def keo_ve(ngay):
    """Lấy dữ liệu của ngày (hoặc của ngày gần nhất trước đó) từ Neon về file đệm."""
    if not KHO: return
    with khoa_ghi():
        try: ds = KHO.doc_ngay(ngay)
        except Exception:
            st.session_state.loi_doc = True
            return
        for loai, (ngay_co, nd) in ds.items():
            if ('ngay', loai, ngay_co) in bo_dem()['cho']: continue      # bản trên máy chủ mới hơn, chưa kịp đẩy lên
            f_dem = file_ngay(loai, ngay_co)
            try:
                with open(f_dem, 'r', encoding='utf-8', newline='') as f: cu = f.read()
            except OSError: cu = None
            if cu != nd: ghi_file(f_dem, nd)

# ---------- Tài khoản ----------
def bam_mat_khau(mk, muoi=None):
    muoi = muoi or secrets.token_hex(16)
    return f"{muoi}${hashlib.pbkdf2_hmac('sha256', str(mk).encode('utf-8'), bytes.fromhex(muoi), 200_000).hex()}"

def dung_mat_khau(u, mk):
    muoi, _, ma = str(u.get('mat_khau', '')).partition('$')
    if muoi == 'sha256':      # mật khẩu admin tạo từ bản app cũ, được đổi sang kiểu mới ngay khi đăng nhập
        return hmac.compare_digest(hashlib.sha256(str(mk).encode('utf-8')).hexdigest(), ma)
    thu = [mk] + ([mk.strip().lower()] if u.get('mac_dinh') else [])
    try: return any(hmac.compare_digest(bam_mat_khau(m, muoi), u['mat_khau']) for m in thu)
    except (KeyError, ValueError): return False

def dat_mat_khau(u, mk, mac_dinh):
    u.update(mat_khau=bam_mat_khau(mk), mac_dinh=mac_dinh, doi_luc=now_vn().isoformat(timespec='seconds'), phien=secrets.token_hex(4))

def loi_mat_khau_moi(tk, moi, lai):
    if len(moi) < 6: return "Mật khẩu mới cần ít nhất 6 ký tự!"
    if moi.lower() == tk.lower(): return "Mật khẩu mới không được trùng tên tài khoản!"
    if moi != lai: return "Hai lần nhập mật khẩu mới chưa khớp!"

def doc_tai_khoan(moi_nhat=False):
    """{'admin': {...}, 'users': {tên đăng nhập: {...}}}. Chỉ đọc; muốn sửa thì dùng sua_kho_tk."""
    if KHO:
        b = bo_dem()
        if moi_nhat or not b['tk'] or time.time() - b['tk_luc'] > 30:
            try: b['tk'], b['tk_luc'] = KHO.doc_cau_hinh('tai_khoan'), time.time()
            except Exception:
                if moi_nhat or not b['tk']: raise RuntimeError("Không kết nối được máy chủ dữ liệu, vui lòng thử lại sau ít phút.")
        return b['tk']
    kho = doc_json_file(os.path.join(_APP_DIR, TAI_KHOAN_FILE), {})
    if 'admin' not in kho:
        kho = tai_khoan_ban_dau(doc_json_file(os.path.join(_APP_DIR, ADMIN_CONFIG_FILE)), kho)
        ghi_file(os.path.join(_APP_DIR, TAI_KHOAN_FILE), json.dumps(kho, ensure_ascii=False, indent=2))
    return kho

def sua_kho_tk(ham):
    """Cho `ham(kho)` sửa bảng tài khoản mới nhất rồi lưu. `ham` trả về chuỗi lỗi nếu không hợp lệ."""
    try:
        with khoa_ghi():
            if KHO:
                loi, moi = KHO.sua_cau_hinh('tai_khoan', ham)
                if not loi: bo_dem().update(tk=moi, tk_luc=time.time())
                return loi or ""
            kho = doc_tai_khoan()
            loi = ham(kho)
            if loi: return loi
            ghi_file(os.path.join(_APP_DIR, TAI_KHOAN_FILE), json.dumps(kho, ensure_ascii=False, indent=2))
            return ""
    except Exception as e:
        print("Lỗi sửa tài khoản:", type(e).__name__)
        return "Chưa lưu được tài khoản lên máy chủ dữ liệu, vui lòng thử lại."

def sua_tai_khoan(ham):
    return sua_kho_tk(lambda kho: ham(kho['users']))

def tim_tk(kho, tk):
    """(thông tin tài khoản, có phải admin không)"""
    if tk.lower() == kho['admin']['tk'].lower(): return kho['admin'], True
    return kho['users'].get(tk.lower()), False

# ---------- Ảnh đại diện: ảnh vuông nhỏ dạng base64, lưu riêng khỏi bảng tài khoản ----------
ANH_FILE = "anh_dai_dien.json"
def doc_anh(tk):
    if KHO:
        try: return clean_str((KHO.doc_cau_hinh(f"anh:{tk.lower()}") or {}).get('anh'))
        except Exception: return ""
    return clean_str((doc_json_file(os.path.join(_APP_DIR, ANH_FILE), {}) or {}).get(tk.lower()))

def luu_anh(tk, anh):
    """Trả về chuỗi lỗi nếu không lưu được; anh="" là bỏ ảnh."""
    try:
        if KHO: KHO.luu_cau_hinh(f"anh:{tk.lower()}", {'anh': anh})
        else:
            with khoa_ghi():
                f = os.path.join(_APP_DIR, ANH_FILE)
                ghi_file(f, json.dumps({**(doc_json_file(f, {}) or {}), tk.lower(): anh}))
        return ""
    except Exception as e:
        print("Lỗi lưu ảnh đại diện:", type(e).__name__)
        return "Chưa lưu được ảnh, vui lòng thử lại sau ít phút."

def thu_nho_anh(du_lieu):
    """Ảnh người dùng gửi -> JPEG vuông 160px. Mã hóa lại nên không giữ vị trí chụp hay dữ liệu lạ trong file gốc."""
    from PIL import Image, ImageOps
    anh = Image.open(io.BytesIO(du_lieu), formats=('JPEG', 'PNG', 'WEBP'))
    if anh.width * anh.height > 60_000_000: raise ValueError("ảnh quá lớn")
    anh = ImageOps.exif_transpose(anh).convert('RGBA')
    nen = Image.new('RGBA', anh.size, '#FFFFFF'); nen.alpha_composite(anh)
    bo = io.BytesIO(); ImageOps.fit(nen.convert('RGB'), (160, 160), Image.Resampling.LANCZOS).save(bo, 'JPEG', quality=85)
    return base64.b64encode(bo.getvalue()).decode('ascii')

SO_GIO_PHIEN = 12
def ma_bam(ma): return hashlib.sha256(ma.encode('utf-8')).hexdigest()

def nho_phien(nd):
    """Cấp mã phiên để tải lại trang không phải đăng nhập lại. Mã nằm trong cookie, hết khi đóng trình duyệt hoặc sau 12 giờ."""
    if not KHO: return
    ma = secrets.token_urlsafe(32)
    try: KHO.tao_phien(ma_bam(ma), nd['tk'], nd['phien'], SO_GIO_PHIEN)
    except Exception: return
    st.session_state.ma_phien = st.session_state.cookie = ma

def vao_phien(tk, u, admin):
    st.session_state.nguoi_dung = {'tk': tk, 'ten': u.get('ten') or tk, 'admin': admin, 'phien': u.get('phien')}
    st.session_state.is_admin = admin

def dang_nhap(user_inp, pass_inp):
    tk, mk = clean_str(user_inp).lower(), str(pass_inp)
    if not tk or not mk: return "Vui lòng nhập tên đăng nhập và mật khẩu."
    try: u, admin = tim_tk(doc_tai_khoan(moi_nhat=True), tk)
    except RuntimeError as e: return str(e)
    # Đếm sai theo tài khoản, dùng chung mọi trình duyệt: tải lại trang không thoát được khóa
    sai = bo_dem()['sai'].setdefault(tk if u else '?', {'lan': 0, 'den': 0.0})
    if u and time.time() < sai['den']:
        return f"Tài khoản này vừa bị nhập sai nhiều lần. Vui lòng thử lại sau {max(1, int(sai['den'] - time.time()))} giây."
    sai['lan'] += 1
    khoa_moi = bool(u) and sai['lan'] % 5 == 0
    if khoa_moi: sai['den'] = time.time() + min(900, 60 * 2 ** min(9, sai['lan'] // 5 - 1))
    if not u: bam_mat_khau(mk)      # tốn thời gian như thật, để không dò được tài khoản nào tồn tại
    if not u or not dung_mat_khau(u, mk):
        if khoa_moi: return f"Đăng nhập sai 5 lần. Tài khoản tạm khóa {max(1, round((sai['den'] - time.time()) / 60))} phút."
        return "Sai tên đăng nhập hoặc mật khẩu!"
    if u.get('khoa'): return "Tài khoản này đang bị khóa. Vui lòng liên hệ admin."
    bo_dem()['sai'].pop(tk, None)
    if u['mat_khau'].startswith('sha256$'):
        sua_kho_tk(lambda kho: kho['admin'].update(mat_khau=bam_mat_khau(mk)))
    vao_phien(u.get('tk') or tk, u, admin)
    nho_phien(st.session_state.nguoi_dung)
    ghi_nhat_ky("Đăng nhập")
    return ""

def dang_xuat():
    if KHO and st.session_state.get('ma_phien'):
        try: KHO.xoa_phien(ma_bam(st.session_state.ma_phien))
        except Exception: pass
    st.session_state.nguoi_dung, st.session_state.is_admin = None, False
    st.session_state.cookie = ""
    st.session_state.da_thu_ma = True      # vừa đăng xuất thì không tự vào lại
    for k in ('nhap_chinh', 'ma_phien', 'anh'): st.session_state.pop(k, None)

def dat_cookie():
    """Ghi hoặc xóa cookie phiên. Giữ khung này tới hết lượt chạy, vì st.rerun() giữa chừng có thể gỡ nó trước khi trình duyệt chạy xong."""
    if 'cookie' not in st.session_state: return
    components.html(f"""<script>
        const w = window.parent, xoa = {json.dumps(not st.session_state.cookie)};
        w.document.cookie = "retime_phien=" + {json.dumps(st.session_state.cookie)} + "; path=/; SameSite=Strict"
            + (w.location.protocol === "https:" ? "; Secure" : "") + (xoa ? "; max-age=0" : "");
    </script>""", height=0)

def ten_nguoi_dung():
    nd = st.session_state.get('nguoi_dung')
    return nd['ten'] if nd else 'Hệ thống'

# ---------- Nhật ký ----------
def doc_nk_file():
    ds = []
    try:
        with open(NHAT_KY_FILE, 'r', encoding='utf-8') as f:
            for dong in f:
                try: ds.append(json.loads(dong))
                except ValueError: continue
    except OSError: pass
    return [d for d in ds if d.get('Thoi_Gian', '') >= han_luu()]

def doc_nhat_ky(ttl=60):
    """Nhật ký trên Neon gộp với file trên máy chủ, mới nhất trước."""
    b = bo_dem()
    if KHO and time.time() - b['nk_luc'] > ttl:
        try: b['nk'], b['nk_luc'] = KHO.doc_nhat_ky(han_luu()), time.time()
        except Exception: pass
    return sorted({d['ID']: d for d in b['nk'] + doc_nk_file()}.values(), key=lambda d: d['Thoi_Gian'], reverse=True)

def ghi_nhat_ky(hanh_dong, chi_tiet="", ngay_lich=""):
    nd = st.session_state.get('nguoi_dung') or {'tk': '', 'ten': 'Hệ thống'}
    moi = {'ID': secrets.token_hex(6), 'Thoi_Gian': now_vn().strftime("%Y-%m-%d %H:%M:%S"), 'Ngay_Lich': ngay_lich,
           'Tai_Khoan': nd['tk'], 'Nguoi_Dung': nd['ten'], 'Hanh_Dong': hanh_dong, 'Chi_Tiet': chi_tiet[:3000]}
    with khoa_ghi():
        ghi_file(NHAT_KY_FILE, "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in doc_nk_file() + [moi]))
        if not KHO: return
        try: KHO.them_nhat_ky([moi])
        except Exception: dong_bo(('nk',))

if KHO and bo_dem()['cho'] and time.time() - bo_dem()['cho_luc'] > 15:
    with khoa_ghi():
        for _v in list(bo_dem()['cho']): dong_bo(_v)

def get_fallback_file(prefix, ext, target_date):
    for i in range(1, DATA_RETENTION_DAYS + 1):
        test_date = target_date - timedelta(days=i)
        test_path = f"{prefix}_{test_date.strftime('%Y-%m-%d')}.{ext}"
        if os.path.exists(test_path): return test_path
    return None

# ==========================================
# CẤU HÌNH ADMIN & DANH MỤC THỦ THUẬT
# ==========================================
def normalize_thongso_df(df):
    if df is None or df.empty:
        return pd.DataFrame(DEFAULT_THONGSO_ROWS, columns=THONGSO_COLS)
    df = df.copy()
    if 'Xep_Cuoi' not in df.columns:
        df['Xep_Cuoi'] = df.get('Ten_Thu_Thuat', pd.Series('', index=df.index)).apply(
            lambda t: norm_key(t) == 'thuycham'
        )
    if 'Ghi_Chu' not in df.columns:
        df['Ghi_Chu'] = ""
    rows = []
    used_codes = set()
    for i, r in df.iterrows():
        ten = re.sub(r'\s*,\s*', ' - ', clean_str(r.get('Ten_Thu_Thuat', '')))      # y lệnh dùng dấu phẩy để ngăn các thủ thuật
        if not ten: continue
        ma = clean_str(r.get('Ma_Thu_Thuat', ''))
        if not ma or ma in used_codes:
            n = 1
            while f"TT{n:02d}" in used_codes: n += 1
            ma = f"TT{n:02d}"
        used_codes.add(ma)
        try: thao_tac = max(1, int(float(r.get('Thoi_Gian_Thao_Tac_Phut', 5))))
        except: thao_tac = 5
        try: cho = max(0, int(float(r.get('Thoi_Gian_Cho_Phut', 0))))
        except: cho = 0
        pt = clean_str(r.get('Nguoi_Phu_Trach', 'KTV')).upper()
        if pt not in ('BS', 'KTV'): pt = 'KTV'
        may = clean_str(r.get('Yeu_Cau_May_Moc', 'Không')) or 'Không'
        gc = clean_str(r.get('Ghi_Chu', ''))
        xc = to_bool(r.get('Xep_Cuoi', norm_key(ten) == 'thuycham'), default=False)
        rows.append({
            'Ma_Thu_Thuat': ma, 'Ten_Thu_Thuat': ten,
            'Thoi_Gian_Thao_Tac_Phut': thao_tac, 'Thoi_Gian_Cho_Phut': cho,
            'Nguoi_Phu_Trach': pt, 'Yeu_Cau_May_Moc': may,
            'Ghi_Chu': gc, 'Xep_Cuoi': xc
        })
    if not rows:
        return pd.DataFrame(DEFAULT_THONGSO_ROWS, columns=THONGSO_COLS)
    out = pd.DataFrame(rows, columns=THONGSO_COLS)
    out['Xep_Cuoi'] = out['Xep_Cuoi'].astype(bool)
    return out.reset_index(drop=True)

def build_default_admin_config():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    xlsx_path = os.path.join(current_dir, 'data.xlsx')
    thongso_rows = list(DEFAULT_THONGSO_ROWS)
    if os.path.exists(xlsx_path):
        try:
            df_xl = pd.read_excel(xlsx_path, sheet_name='Thong_So_Co_Dinh')
            df_xl = normalize_thongso_df(df_xl)
            if not df_xl.empty:
                thongso_rows = df_xl.to_dict('records')
        except Exception:
            pass
    return {
        "rules": dict(DEFAULT_RULES),
        "machine_defaults": dict(DEFAULT_MACHINE_CAPS),
        "thong_so": thongso_rows,
    }

def _parse_raw_admin_config(raw, default_cfg):
    merged_rules = {**DEFAULT_RULES, **(raw.get("rules") or {})}
    raw_mach = raw.get("machine_defaults")
    source_mach = raw_mach if (isinstance(raw_mach, dict) and len(raw_mach) > 0) else DEFAULT_MACHINE_CAPS
    cleaned_mach = {}
    for k, v in source_mach.items():
        name_k = clean_str(k)
        if not name_k or name_k in ('Không', 'Không dùng máy'): continue
        try: cleaned_mach[name_k] = max(0, int(v))
        except: cleaned_mach[name_k] = 1
    df_ts = normalize_thongso_df(pd.DataFrame(raw.get("thong_so") or default_cfg["thong_so"]))
    return {
        "updated_at": clean_str(raw.get("updated_at", "")),
        "rules": merged_rules,
        "machine_defaults": cleaned_mach,
        "thong_so": df_ts.to_dict('records'),
    }

def load_admin_config():
    cfg_path = os.path.join(_APP_DIR, ADMIN_CONFIG_FILE)
    default_cfg, local_raw = build_default_admin_config(), doc_json_file(cfg_path)
    chosen_raw, tren_neon = local_raw, False
    if KHO:
        try:
            cloud_raw = KHO.doc_cau_hinh('he_thong')
            if cloud_raw: chosen_raw, tren_neon = cloud_raw, True
        except Exception: tren_neon = True      # đọc hỏng: dùng bản trên máy chủ, không ghi đè Neon
    parsed = _parse_raw_admin_config(chosen_raw, default_cfg) if chosen_raw else default_cfg
    parsed["updated_at"] = parsed.get("updated_at") or now_vn().isoformat(timespec="seconds")
    if parsed != local_raw:
        try: ghi_file(cfg_path, json.dumps(parsed, ensure_ascii=False, indent=2))
        except OSError: pass
    if KHO and not tren_neon:
        try: KHO.luu_cau_hinh('he_thong', parsed)
        except Exception: pass
    return parsed

def save_admin_config(cfg, sync_excel=True):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(current_dir, ADMIN_CONFIG_FILE)
    df_ts = normalize_thongso_df(pd.DataFrame(cfg.get("thong_so", [])))
    cfg["thong_so"] = df_ts.to_dict('records')
    cfg["updated_at"] = now_vn().isoformat(timespec="seconds")
    try: ghi_file(cfg_path, json.dumps(cfg, ensure_ascii=False, indent=2))
    except OSError: pass
    st.session_state.admin_cloud_ok = None
    if KHO:
        try:
            KHO.luu_cau_hinh('he_thong', cfg)
            st.session_state.admin_cloud_ok = True
        except Exception: st.session_state.admin_cloud_ok = False
    excel_err = None
    if sync_excel:
        xlsx_path = os.path.join(current_dir, 'data.xlsx')
        if os.path.exists(xlsx_path):
            try:
                with pd.ExcelWriter(xlsx_path, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
                    df_ts.to_excel(writer, sheet_name='Thong_So_Co_Dinh', index=False)
            except Exception as e:
                excel_err = str(e)
    return excel_err

if not KHO: doc_tai_khoan()      # chế độ offline: tách mật khẩu admin khỏi file cấu hình cũ trước khi file được ghi lại
# Nạp lại cấu hình khi admin ở phiên khác vừa lưu
_cfg_path = os.path.join(_APP_DIR, ADMIN_CONFIG_FILE)
if 'admin_cfg' not in st.session_state:
    st.session_state.admin_cfg = load_admin_config()
elif mtime(_cfg_path) != st.session_state.get('admin_cfg_mtime'):
    try:
        with open(_cfg_path, 'r', encoding='utf-8') as _f:
            st.session_state.admin_cfg = _parse_raw_admin_config(json.load(_f), build_default_admin_config())
    except Exception: pass
st.session_state.admin_cfg_mtime = mtime(_cfg_path)
if 'is_admin' not in st.session_state:
    st.session_state.is_admin = False

admin_cfg = st.session_state.admin_cfg
rules_cfg = admin_cfg["rules"]
df_thongso = normalize_thongso_df(pd.DataFrame(admin_cfg["thong_so"]))

# Tham số thời gian đang áp dụng từ cài đặt Admin
TG_KHAM = max(1, int(rules_cfg.get("tg_kham_phut", 5)))
TG_SAU_KHAM = max(0, int(rules_cfg.get("tg_cho_sau_kham_phut", 6)))
TG_BUFFER = max(0, int(rules_cfg.get("tg_nghi_giua_2_bn_phut", 2)))
LUNCH_START = parse_time_input(rules_cfg.get("lunch_start", "11:00")) or "11:00"
LUNCH_END = parse_time_input(rules_cfg.get("lunch_end", "13:00")) or "13:00"
HC_RANGES = [("07:00", LUNCH_START), (LUNCH_END, "17:00")]
CA_DEFAULTS = {
    "Sáng": (parse_time_input(rules_cfg.get("ca_sang_start", "07:10")) or "07:10", parse_time_input(rules_cfg.get("ca_sang_end", "11:00")) or "11:00"),
    "Chiều": (parse_time_input(rules_cfg.get("ca_chieu_start", "13:00")) or "13:00", parse_time_input(rules_cfg.get("ca_chieu_end", "17:00")) or "17:00"),
    "Cả ngày": (parse_time_input(rules_cfg.get("ca_ngay_start", "07:10")) or "07:10", parse_time_input(rules_cfg.get("ca_ngay_end", "17:00")) or "17:00"),
}
DEFAULT_OT = clean_str(rules_cfg.get("default_ot", "11:00-12:00, 17:00-18:00")) or "11:00-12:00, 17:00-18:00"
MACHINE_DEFAULTS = dict(admin_cfg.get("machine_defaults") or DEFAULT_MACHINE_CAPS)

danh_sach_thu_thuat = df_thongso['Ten_Thu_Thuat'].tolist()
ma_thu_thuat_dict = dict(zip(df_thongso['Ten_Thu_Thuat'], df_thongso['Ma_Thu_Thuat']))
tt_lookup = {norm_key(t): t for t in danh_sach_thu_thuat}
tt_role = dict(zip(df_thongso['Ten_Thu_Thuat'], df_thongso['Nguoi_Phu_Trach']))
tt_last_set = {r['Ten_Thu_Thuat'] for _, r in df_thongso.iterrows() if to_bool(r.get('Xep_Cuoi', False), False)}

def canonicalize_tt_name(name):
    c = clean_str(name)
    if not c: return ""
    if c in ma_thu_thuat_dict: return c
    k = norm_key(c)
    if k in tt_lookup: return tt_lookup[k]
    if re.match(r'^hongngoai\d+$', k):
        return tt_lookup.get('dieutribanghongngoai', LEGACY_TT_ALIASES.get('hongngoai', 'Điều trị bằng hồng ngoại'))
    alias_target = LEGACY_TT_ALIASES.get(k)
    if alias_target:
        if alias_target in ma_thu_thuat_dict: return alias_target
        ak = norm_key(alias_target)
        if ak in tt_lookup: return tt_lookup[ak]
    return c

def is_hong_ngoai_job(may_moc, task_name):
    return norm_key(may_moc) == 'mayhongngoai' or norm_key(task_name) in ('dieutribanghongngoai', 'hongngoai')

def sanitize_bn_list(bn_list):
    for bn in bn_list:
        bn['Gio_Ra_Vien'] = clean_str(bn.get('Gio_Ra_Vien', ""))
        bn['Gio_Kham'] = clean_str(bn.get('Gio_Kham', ""))
        bn['Kham_Benh'] = to_bool(bn.get('Kham_Benh', True), default=True)
        yl_raw = [canonicalize_tt_name(t) for t in clean_str(bn.get('Y_Lenh', '')).split(",") if clean_str(t)]
        yl = list(dict.fromkeys([t for t in yl_raw if t]))
        bn['Y_Lenh'] = ", ".join(yl)
        ut_raw = [canonicalize_tt_name(t) for t in clean_str(bn.get('Uu_Tien', '')).split(",") if clean_str(t)]
        bn['Uu_Tien'] = ", ".join(dict.fromkeys([t for t in ut_raw if t in yl]))
    return bn_list

def get_uu_tien(bn):
    return {t.strip() for t in clean_str(bn.get('Uu_Tien', '')).split(",") if t.strip()}

def get_default_ns():
    return pd.DataFrame({
        'Di_Lam': [True]*11,
        'Ma_Nhan_Vien': ['bs-Quyen', 'bs-Hong', 'bs-Trung', 'bs-Thu', 'bs-Vy', 'bs-Thanh', 'bs-Nha', 'ktv-Huu', 'ktv-Duyen', 'ktv-LuanPhien1', 'ktv-LuanPhien2'],
        'Ten_Nhan_Vien': ['Bs. Chung Tú Quyên', 'Bs. Đậu Thị Hồng', 'Bs. Hoàng Thế Trung', 'Bs. Huỳnh Anh Thư', 'Bs. Lê Uyên Phương Vy', 'Bs. Phạm Quốc Thanh', 'Bs. Cao Pha Nha', 'KTV. Phan Phúc Hữu', 'KTV. Nguyễn Mỹ Duyên', 'KTV Luân Phiên 1', 'KTV Luân Phiên 2'],
        'Ca_Lam_Viec': ['Cả ngày']*11, 'Gio_Bat_Dau': [CA_DEFAULTS['Cả ngày'][0]]*11, 'Gio_Tan_Ca': [CA_DEFAULTS['Cả ngày'][1]]*11,
        'Tang_Ca': [False]*11, 'Gio_Tang_Ca': ['']*11, 'Ghi_Chu': ['']*11
    })

COT_LICH = ['Task', 'Base_Task', 'Loai_Thoi_Gian', 'Ma_BN', 'Ten_BN', 'Nhan_Vien', 'Ten_NV_Full', 'Start', 'Finish',
            'Thay_Doi', 'Gio_Cu', 'Tang_Ca', 'Uu_Tien', 'Chinh_Tay', 'May_So', 'Gio_Hen']

def tinh_thong_ke(df, so_may):
    """Số liệu một ngày cho thống kê tháng, chỉ gồm mã BN, không có tên."""
    d = df.copy()
    for c in ('Tang_Ca', 'Base_Task', 'Loai_Thoi_Gian'):
        d[c] = d[c].apply(clean_str) if c in d.columns else ''
    d['Phut'] = ((pd.to_datetime(d['Finish']) - pd.to_datetime(d['Start'])).dt.total_seconds() / 60).round().astype(int)
    d['Viec'] = [v if v == xl.KHAM else canonicalize_tt_name(v) for v in d['Base_Task'].where(d['Base_Task'] != '', d['Task'].astype(str).str.removesuffix(" - Lưu"))]
    lam = d[d['Loai_Thoi_Gian'] != "Theo dõi"]
    luot = [[nv, clean_str(g['Ten_NV_Full'].iloc[0]), viec, len(g), int(g['Phut'].sum()), int(g.loc[g['Tang_Ca'] != '', 'Phut'].sum())]
            for (nv, viec), g in lam.groupby(['Nhan_Vien', 'Viec'])]
    may_cua = {t: m for t, m in zip(df_thongso['Ten_Thu_Thuat'], df_thongso['Yeu_Cau_May_Moc']) if m not in xl.KHONG_MAY}
    d['May'], lam_may = d['Viec'].map(may_cua), lam['Viec'].map(may_cua)
    may = {m: [int((lam_may == m).sum()), int(g['Phut'].sum()), int(so_may.get(m, MACHINE_DEFAULTS.get(m, 1)))] for m, g in d.dropna(subset=['May']).groupby('May')}
    return {'bn': sorted(set(d['Ma_BN'].astype(str))), 'luot': luot, 'may': may}

def so_may_cua(df_may):
    return {clean_str(r['Ten_May']): int(r['So_Luong']) for _, r in df_may.iterrows()}

def save_ns_data_db(df, date_str):
    df_save = df.drop(columns=['STT']) if 'STT' in df.columns else df
    luu_file_ngay('ns', date_str, df_save.to_csv(index=False))

def save_bn_data_db(bn_list, date_str):
    luu_file_ngay('bn', date_str, json.dumps(bn_list, ensure_ascii=False, indent=2))

def save_sched_data_db(df, date_str):
    luu_file_ngay('sched', date_str, df.to_json(orient='records', date_format='iso'))
    luu_file_ngay('tk', date_str, None if df.empty else json.dumps(tinh_thong_ke(df, so_may_cua(st.session_state.may_data)), ensure_ascii=False))

def sao_luu_sheet(conn, ngay):
    """Chép toàn bộ dữ liệu sang các trang SaoLuu_* của Google Sheets, mỗi ngày một lần, chạy nền."""
    from kho_neon import bang_sao_luu
    try:
        if not KHO.gianh_viec('sao_luu', ngay): return
        for ten, df in bang_sao_luu(KHO).items():
            for cho in (30, 300, None):
                try:
                    try: conn.update(worksheet=f"SaoLuu_{ten}", data=df)
                    except Exception as e:
                        if type(e).__name__ != 'WorksheetNotFound': raise
                        conn.create(worksheet=f"SaoLuu_{ten}", data=df)
                    break
                except Exception:
                    if cho is None: raise
                    time.sleep(cho)      # Google Sheets hay từ chối tạm thời khi ghi dồn
        KHO.luu_cau_hinh('sao_luu_xong', now_vn().strftime("%H:%M %d/%m/%Y"))
    except Exception as e:
        print("Sao lưu sang Google Sheets chưa xong:", type(e).__name__)
        try: KHO.luu_cau_hinh('sao_luu', '')      # nhả việc để lần mở máy chủ sau chạy lại
        except Exception: pass

@st.cache_resource(max_entries=2, show_spinner=False)
def viec_hang_ngay(ngay):
    """Dọn dữ liệu quá hạn, bổ sung thống kê cho các ngày chưa có, sao lưu."""
    KHO.don_dep(han_luu(), han_luu(THANG_GIU_THONG_KE * 31))
    for n in KHO.lich_thieu_tk():
        try:
            may = KHO.doc_mot('may', n)
            tk = tinh_thong_ke(pd.DataFrame(json.loads(KHO.doc_mot('sched', n))), so_may_cua(pd.read_csv(io.StringIO(may))) if may else {})
            KHO.luu_ngay('tk', n, json.dumps(tk, ensure_ascii=False))
        except (ValueError, KeyError, TypeError) as e: print("Không tính được thống kê ngày", n, type(e).__name__)
    if CO_SHEET: threading.Thread(target=sao_luu_sheet, args=(mo_sheet(), ngay), daemon=True).start()
    return True

def normalize_ns(df):
    df = df.copy()
    if 'STT' in df.columns: df = df.drop(columns=['STT'])
    legacy = 'Gio_Tan_Ca' not in df.columns
    for col in ['Ma_Nhan_Vien', 'Ten_Nhan_Vien', 'Ca_Lam_Viec', 'Gio_Bat_Dau', 'Gio_Tan_Ca', 'Gio_Tang_Ca', 'Ghi_Chu']:
        if col not in df.columns: df[col] = ""
        df[col] = df[col].apply(clean_str).astype(object)
    df['Di_Lam'] = df['Di_Lam'].apply(lambda v: to_bool(v, True)).astype(bool) if 'Di_Lam' in df.columns else True
    df['Tang_Ca'] = df['Tang_Ca'].apply(lambda v: to_bool(v, False)).astype(bool) if 'Tang_Ca' in df.columns else False
    for i in df.index:
        ca = df.at[i, 'Ca_Lam_Viec'] if df.at[i, 'Ca_Lam_Viec'] in CA_DEFAULTS else 'Cả ngày'
        df.at[i, 'Ca_Lam_Viec'] = ca
        d_s, d_e = CA_DEFAULTS[ca]
        gbd = parse_time_input(df.at[i, 'Gio_Bat_Dau']) or d_s
        if legacy and ca == 'Chiều' and gbd < LUNCH_END: gbd = d_s
        df.at[i, 'Gio_Bat_Dau'] = gbd
        df.at[i, 'Gio_Tan_Ca'] = parse_time_input(df.at[i, 'Gio_Tan_Ca']) or d_e
        ot = parse_time_ranges(df.at[i, 'Gio_Tang_Ca'])
        if ot: df.at[i, 'Gio_Tang_Ca'] = format_time_ranges(ot)
        elif df.at[i, 'Tang_Ca']: df.at[i, 'Gio_Tang_Ca'] = DEFAULT_OT
    extra = [c for c in df.columns if c not in NS_COLS]
    return df[NS_COLS + extra].reset_index(drop=True)

def get_default_may(cfg=None):
    cur_cfg = cfg if cfg is not None else st.session_state.get('admin_cfg', admin_cfg)
    cur_ts = normalize_thongso_df(pd.DataFrame(cur_cfg.get("thong_so", [])))
    cur_mdefs = dict(cur_cfg.get("machine_defaults") or DEFAULT_MACHINE_CAPS)
    rows, seen = [], {}
    for _, r in cur_ts.iterrows():
        may = clean_str(r['Yeu_Cau_May_Moc'])
        if not may or may in ('Không', 'Không dùng máy'): continue
        tt = clean_str(r['Ten_Thu_Thuat'])
        pt = clean_str(r['Nguoi_Phu_Trach'])
        thao_tac = int(r['Thoi_Gian_Thao_Tac_Phut'])
        cho = int(r['Thoi_Gian_Cho_Phut'])
        tg_str = f"{thao_tac}p + {cho}p chờ" if cho > 0 else f"{thao_tac}p"
        if may not in seen:
            def_cap = int(cur_mdefs.get(may, 1))
            seen[may] = len(rows)
            rows.append({
                'Ten_May': may, 'Thu_Thuat': tt, 'Phu_Trach': pt, 'Thoi_Gian': tg_str,
                'So_Luong_Mac_Dinh': def_cap, 'So_Luong': def_cap, 'Ghi_Chu': ''
            })
        else:
            idx = seen[may]
            if tt not in rows[idx]['Thu_Thuat'].split(', '):
                rows[idx]['Thu_Thuat'] += f", {tt}"
            if pt not in rows[idx]['Phu_Trach'].split('/'):
                rows[idx]['Phu_Trach'] += f"/{pt}"
    for m_extra, cap_extra in cur_mdefs.items():
        if m_extra and m_extra not in ('Không', 'Không dùng máy') and m_extra not in seen:
            seen[m_extra] = len(rows)
            rows.append({
                'Ten_May': m_extra, 'Thu_Thuat': '(Chưa gắn thủ thuật)', 'Phu_Trach': '-', 'Thoi_Gian': '-',
                'So_Luong_Mac_Dinh': int(cap_extra), 'So_Luong': int(cap_extra), 'Ghi_Chu': ''
            })
    return pd.DataFrame(rows, columns=MAY_COLS)

def normalize_may(df, cfg=None):
    cur_cfg = cfg if cfg is not None else st.session_state.get('admin_cfg', admin_cfg)
    cur_mdefs = dict(cur_cfg.get("machine_defaults") or DEFAULT_MACHINE_CAPS)
    base = get_default_may(cur_cfg)
    if df is None or df.empty or 'Ten_May' not in df.columns:
        return base
    sl_map, gc_map = {}, {}
    for _, r in df.iterrows():
        m = clean_str(r.get('Ten_May', ''))
        if not m: continue
        try:
            v = int(float(r.get('So_Luong', cur_mdefs.get(m, 1))))
            sl_map[m] = max(0, v)
        except (TypeError, ValueError):
            pass
        gc_map[m] = clean_str(r.get('Ghi_Chu', ''))
    for i in base.index:
        m = base.at[i, 'Ten_May']
        if m in sl_map: base.at[i, 'So_Luong'] = sl_map[m]
        if m in gc_map: base.at[i, 'Ghi_Chu'] = gc_map[m]
    base['So_Luong'] = base['So_Luong'].astype(int)
    base['So_Luong_Mac_Dinh'] = base['So_Luong_Mac_Dinh'].astype(int)
    return base[MAY_COLS].reset_index(drop=True)

def save_may_data_db(df, date_str):
    df_save = df[['Ten_May', 'So_Luong', 'Ghi_Chu']].copy()
    luu_file_ngay('may', date_str, df_save.to_csv(index=False))

# ==========================================
# CỔNG ĐĂNG NHẬP: CHƯA ĐĂNG NHẬP THÌ DỪNG TẠI ĐÂY
# ==========================================
st.session_state.setdefault('nguoi_dung', None)
def khoi_phuc_phien(ma):
    """Mở lại phiên từ mã trong cookie; mỗi phiên trình duyệt chỉ thử một lần."""
    st.session_state.da_thu_ma = True
    try:
        p = KHO.doc_phien(ma_bam(ma))
        u, admin = tim_tk(doc_tai_khoan(moi_nhat=True), p[0]) if p else (None, False)
        if u and not u.get('khoa') and u.get('phien') == p[1]:
            vao_phien(p[0], u, admin)
            st.session_state.ma_phien = ma
            return True
    except Exception as e: print("Không khôi phục được phiên:", type(e).__name__)
    return False

if KHO and not st.session_state.nguoi_dung and not st.session_state.get('da_thu_ma'):
    try: _ma = st.context.cookies.get('retime_phien')
    except Exception: _ma = None
    if _ma: khoi_phuc_phien(_ma)

def hoi_ma_phien():
    """Streamlit Cloud không chuyển cookie của app tới máy chủ, nên nhờ trình duyệt đọc rồi gửi vào."""
    doc = st.components.v2.component("retime_doc_phien", js="""export default function({ setTriggerValue }) {
        const m = document.cookie.match(/(?:^|; )retime_phien=([^;]+)/);
        if (m) setTriggerValue('ma', m[1]);
    }""")
    ma = doc(key="doc_phien", on_ma_change=lambda: None).ma
    if ma and khoi_phuc_phien(str(ma)): st.rerun()

# Tài khoản bị khóa, xóa hoặc đặt lại mật khẩu thì phiên đang mở phải thoát
_tk_ht = {}
if st.session_state.nguoi_dung:
    try:
        _tk_ht = tim_tk(doc_tai_khoan(), st.session_state.nguoi_dung['tk'])[0]
        if not _tk_ht or _tk_ht.get('khoa') or _tk_ht.get('phien') != st.session_state.nguoi_dung.get('phien'):
            dang_xuat()
            st.session_state.tb_dang_nhap = "Phiên đăng nhập đã hết hiệu lực vì tài khoản vừa được thay đổi. Vui lòng đăng nhập lại."
    except RuntimeError: _tk_ht = {}

def the_dang_nhap(tieu_de, mo_ta):
    """Thẻ trắng giữa màn hình, nền chuyển màu nhạt."""
    st.markdown("""<style>
        .stApp { background: linear-gradient(135deg, #DDF7EC 0%, #F3F6F9 38%, #F1F5F9 100%) !important; }
        [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"], [data-testid="stHeaderLogo"] { display: none !important; }
        [data-testid="stHeader"] { background: transparent !important; }
        .block-container { padding-top: clamp(1.5rem, 9vh, 6rem) !important; }
        .st-key-the_dn { width: 100% !important; max-width: 402px; margin: 0 auto; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
            padding: 28px 28px 26px !important; box-shadow: 0 10px 30px rgba(15, 23, 42, 0.07); gap: 0.75rem !important; }
        .st-key-the_dn [data-testid="stForm"] { border: none !important; padding: 0 !important; }
        .dn-dau { text-align: center; padding-bottom: 20px; }
        .dn-dau img { width: 60px; height: 60px; border-radius: 12px; border: 1px solid #BAE6FD; padding: 3px; background: #FFFFFF; }
        .dn-ten { font-size: 1.32rem; font-weight: 700; color: #0F172A; margin: 10px 0 4px; line-height: 1.3; }
        .dn-mo-ta { font-size: 0.86rem; color: #475569; line-height: 1.5; }
        .st-key-the_dn [data-testid="stWidgetLabel"] p { font-size: 0.86rem !important; font-weight: 500 !important; color: #334155 !important; }
        .st-key-the_dn [data-testid="stTextInputRootElement"] { border: 1px solid #CBD5E1 !important; border-radius: 8px !important; background: #FFFFFF !important; }
        .st-key-the_dn [data-testid="stTextInputRootElement"]:focus-within { border-color: #0F766E !important; box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.15) !important; }
        .st-key-the_dn [data-testid="stTextInputRootElement"] > div, .st-key-the_dn input { background: transparent !important; }
        .st-key-the_dn input { font-family: 'Be Vietnam Pro', sans-serif !important; }
        .st-key-the_dn [data-testid="InputInstructions"] { display: none !important; }
        .st-key-the_dn button[kind="primaryFormSubmit"] { background: #0F766E !important; border-color: #0F766E !important; color: #FFFFFF !important;
            border-radius: 8px !important; min-height: 40px; margin-top: 6px; }
        .st-key-the_dn button[kind="primaryFormSubmit"] p { font-weight: 600 !important; }
        .st-key-the_dn button[kind="primaryFormSubmit"]:hover { background: #115E59 !important; border-color: #115E59 !important; }
    </style>""", unsafe_allow_html=True)
    the = st.container(key="the_dn")
    logo = f"<img src='{_LOGO_DATA_URI}' alt='reTIME'>" if _LOGO_DATA_URI else ""
    the.markdown(f"<div class='dn-dau'>{logo}<div class='dn-ten'>{html_escape(tieu_de)}</div><div class='dn-mo-ta'>{html_escape(mo_ta)}</div></div>", unsafe_allow_html=True)
    return the

def dung_o_cong():
    dat_cookie()
    st.session_state.pop('cookie', None)
    st.stop()

if not st.session_state.nguoi_dung:
    with the_dang_nhap("Đăng nhập", "Hệ thống xếp lịch điều trị Y học cổ truyền"):
        if 'tb_dang_nhap' in st.session_state: st.warning(st.session_state.pop('tb_dang_nhap'))
        with st.form("dang_nhap", border=False):
            _u_nhap = st.text_input("Tên đăng nhập", key="dn_tk", autocomplete="username")
            _p_nhap = st.text_input("Mật khẩu", type="password", key="dn_mk", autocomplete="current-password")
            _cho_loi = st.empty()
            if st.form_submit_button("Đăng nhập", type="primary", icon=":material/login:", use_container_width=True):
                _loi = dang_nhap(_u_nhap, _p_nhap)
                if _loi: _cho_loi.error(_loi)
                else: st.rerun()
    if KHO and not st.session_state.get('da_thu_ma'): hoi_ma_phien()
    dung_o_cong()

if _tk_ht.get('mac_dinh'):
    _nd = st.session_state.nguoi_dung
    with the_dang_nhap("Đặt mật khẩu mới", f"Xin chào {_nd['ten']}. Tài khoản đang dùng mật khẩu mặc định, vui lòng đặt mật khẩu riêng để tiếp tục."):
        with st.form("mk_dau", border=False):
            _m1 = st.text_input("Mật khẩu mới (ít nhất 6 ký tự)", type="password", key="mkd_1", autocomplete="new-password")
            _m2 = st.text_input("Nhập lại mật khẩu mới", type="password", key="mkd_2", autocomplete="new-password")
            _cho_loi = st.empty()
            if st.form_submit_button("Lưu và tiếp tục", type="primary", icon=":material/check:", use_container_width=True):
                def _dat_dau(kho):
                    u = tim_tk(kho, _nd['tk'])[0]
                    loi = loi_mat_khau_moi(_nd['tk'], _m1, _m2) if u else "Tài khoản không còn tồn tại."
                    if loi: return loi
                    dat_mat_khau(u, _m1, False)
                    _nd['phien'] = u['phien']
                _loi = sua_kho_tk(_dat_dau)
                if _loi: _cho_loi.error(_loi)
                else:
                    nho_phien(_nd)
                    ghi_nhat_ky("Đổi mật khẩu")
                    st.rerun()
        if st.button("Đăng xuất", key="mkd_thoat", use_container_width=True):
            dang_xuat()
            st.rerun()
    dung_o_cong()

dat_cookie()
if KHO:
    try: viec_hang_ngay(now_vn().strftime("%Y-%m-%d"))
    except Exception as _e: print("Việc hằng ngày chưa chạy được:", type(_e).__name__)

def khung_tai_khoan():
    """Nội dung mở ra khi bấm vào tên tài khoản: đổi mật khẩu, đổi ảnh đại diện."""
    nd, co_anh = st.session_state.nguoi_dung, bool(st.session_state.anh)
    st.markdown(f"<div class='tk-dau'><div class='tk-anh' style=\"{_nen_anh}\">{'' if co_anh else _chu_dau}</div><div><div class='tk-ten'>{html_escape(nd['ten'])}</div>"
                f"<div class='tk-phu'>{html_escape(nd['tk'])} · {'Quản trị viên, toàn quyền' if nd['admin'] else 'Nhân viên'}</div></div></div>", unsafe_allow_html=True)
    if 'tb_tk' in st.session_state: st.success(st.session_state.pop('tb_tk'), icon=":material/check_circle:")
    tab_mk, tab_anh = st.tabs([":material/key: Đổi mật khẩu", ":material/photo_camera: Ảnh đại diện"])
    with tab_mk:
        with st.form("tk_doi_mk", clear_on_submit=True, border=False):
            cu = st.text_input("Mật khẩu hiện tại", type="password", key="tk_mk_cu", autocomplete="off")
            moi = st.text_input("Mật khẩu mới (ít nhất 6 ký tự)", type="password", key="tk_mk_moi", autocomplete="new-password")
            lai = st.text_input("Nhập lại mật khẩu mới", type="password", key="tk_mk_lai", autocomplete="new-password")
            if st.form_submit_button("Cập nhật mật khẩu", type="primary", use_container_width=True):
                def _doi(kho):
                    u = tim_tk(kho, nd['tk'])[0]
                    if not u or not dung_mat_khau(u, cu): return "Mật khẩu hiện tại không đúng!"
                    loi = loi_mat_khau_moi(nd['tk'], moi, lai)
                    if loi: return loi
                    dat_mat_khau(u, moi, False)
                    nd['phien'] = u['phien']
                loi = sua_kho_tk(_doi)
                if loi: st.error(loi)
                else:
                    nho_phien(nd)
                    ghi_nhat_ky("Đổi mật khẩu")
                    st.session_state.tb_tk = "Đã đổi mật khẩu."
                    st.rerun()      # lượt chạy sau mới gửi được mã phiên mới cho trình duyệt
    with tab_anh:
        with st.form("tk_doi_anh", clear_on_submit=True, border=False):
            tep = st.file_uploader("Chọn ảnh JPG, PNG hoặc WEBP (tối đa 10 MB)", type=['jpg', 'jpeg', 'png', 'webp'], max_upload_size=10, key="tk_anh_tep")
            st.caption("App tự cắt ảnh thành hình vuông ở giữa.")
            if st.form_submit_button("Lưu ảnh đại diện", type="primary", use_container_width=True):
                if tep is None: st.error("Vui lòng chọn một ảnh trước.")
                else:
                    try: anh, loi = thu_nho_anh(tep.getvalue()), ""
                    except Exception: anh, loi = "", "Không đọc được ảnh này. Vui lòng chọn ảnh JPG, PNG hoặc WEBP khác."
                    loi = loi or luu_anh(nd['tk'], anh)
                    if loi: st.error(loi)
                    else:
                        st.session_state.anh, st.session_state.tb_tk = anh, "Đã đổi ảnh đại diện."
                        st.rerun()
        if co_anh and st.button("Bỏ ảnh, dùng chữ cái đầu", icon=":material/delete:", key="tk_bo_anh", use_container_width=True):
            loi = luu_anh(nd['tk'], "")
            if loi: st.error(loi)
            else:
                st.session_state.anh, st.session_state.tb_tk = "", "Đã bỏ ảnh đại diện."
                st.rerun()

# ==========================================
# HEADER & THANH CÔNG CỤ CHÍNH
# ==========================================
sync_pill = "<span class='status-pill pill-online'><span class='cham'></span>Neon Online</span>" if KHO else "<span class='status-pill pill-offline'><span class='cham'></span>Lưu nội bộ (Offline)</span>"
_nd = st.session_state.nguoi_dung
if 'anh' not in st.session_state: st.session_state.anh = doc_anh(_nd['tk'])
if not re.fullmatch(r'[A-Za-z0-9+/=]*', st.session_state.anh): st.session_state.anh = ""
_chu_dau = next((c for c in reversed([w[0] for w in re.findall(r'\w+', _nd['ten'])]) if c.isalnum()), 'A').upper()
_nen_anh = f"background-image:url(data:image/jpeg;base64,{st.session_state.anh})" if st.session_state.anh else ""
hero_logo_html = f"<img src='{_LOGO_DATA_URI}' alt='reTIME' class='retime-hero-logo'>" if _LOGO_DATA_URI else ""

with st.container(key="hero", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.markdown(f"""
<div class='retime-hero-left'>
    {hero_logo_html}
    <h1 class='retime-brand'><span style='color:#E11D48;'>re</span><span style='color:#0284C7;'>TIME</span><span style='color:#0F172A;'> — Tối ưu Lịch Điều trị YHCT</span></h1>
</div>
""", unsafe_allow_html=True, width="content")
    with st.container(key="hero_phai", horizontal=True, vertical_alignment="center", width="content"):
        st.markdown(f"""<div class='hero-badges'><button id='retime-install-btn' type='button' class='retime-install-btn' title='Cài đặt reTIME thành ứng dụng trên điện thoại / máy tính'>{ic('install_desktop')}<span class='nut-chu'>Cài đặt app</span></button>{sync_pill}</div>
<style>.st-key-tk_nut button {{ --chu-dau: '{'' if _nen_anh else _chu_dau}'; }} .st-key-tk_nut button::before {{ {_nen_anh} }}</style>""", unsafe_allow_html=True, width="content")
        with st.container(key="tk_nut", width="content"):
            with st.popover(_nd['ten'], help="Tài khoản: đổi mật khẩu, đổi ảnh đại diện"):
                with st.container(key="tk_khung"): khung_tai_khoan()
        with st.container(key="tk_thoat", width="content"):
            if st.button("Đăng xuất", icon=":material/logout:", help="Đăng xuất", key="tk_logout"):
                dang_xuat()
                st.rerun()

# Thanh bên: xem nhanh quy tắc
with st.sidebar:
    if _LOGO_DATA_URI:
        st.markdown(f"""
        <div class='sidebar-brand-box'>
            <img src='{_LOGO_DATA_URI}' alt='reTIME' class='sidebar-brand-logo'>
            <div>
                <div class='sidebar-brand-title'><span style='color:#E11D48;'>re</span><span style='color:#0284C7;'>TIME</span></div>
                <div class='sidebar-brand-sub'>Tối ưu Lịch Lâm sàng</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("### :material/rule: Quy tắc hiện tại")
    st.markdown(f"""
    - **Khám bệnh:** {TG_KHAM} phút/BN
    - **Chờ sau khám:** {TG_SAU_KHAM} phút
    - **Nghỉ chuyển ca:** {TG_BUFFER} phút
    - **Nghỉ trưa:** {LUNCH_START} – {LUNCH_END}
    - **Xếp sau cùng:** {', '.join(sorted(tt_last_set)) or 'Không có'}
    """)

# Thanh công cụ: chọn ngày & làm mới dữ liệu ngày
col_date, col_btn = st.columns(2, gap="medium")
with col_date, st.container(key="o_ngay"):
    st.markdown(f"<div class='o-ten'>{ic('calendar_month')} Ngày làm việc</div>", unsafe_allow_html=True)
    selected_date = st.date_input(
        "Chọn Ngày làm việc",
        value=st.session_state.get('selected_date', now_vn().date()),
        format="DD/MM/YYYY",
        key="main_date",
        label_visibility="collapsed"
    )
date_str = selected_date.strftime("%Y-%m-%d")

with col_btn, st.container(key="o_lam_moi"):
    st.markdown(f"<div class='o-ten'>{ic('restart_alt')} Dữ liệu của ngày</div>", unsafe_allow_html=True)
    with st.popover("Làm mới dữ liệu ngày", use_container_width=True):
        st.write(f"Xóa **toàn bộ bệnh nhân và lịch** của ngày **{selected_date.strftime('%d/%m/%Y')}** cho mọi người dùng? Không khôi phục lại được.")
        if st.button("Xóa hết và làm lại từ đầu", type="primary", use_container_width=True, key=f"xoa_ngay_{date_str}"):
            for _loai in ('sched', 'tk'): luu_file_ngay(_loai, date_str, None)
            luu_file_ngay('bn', date_str, "[]")
            st.session_state.bn_list = []
            if 'df_schedule' in st.session_state: del st.session_state['df_schedule']
            st.session_state.unscheduled_logs = []
            for _k in ('nhap_chinh', 'lich_truoc'): st.session_state.pop(_k, None)
            ghi_nhat_ky("Làm mới dữ liệu ngày", "Xóa danh sách bệnh nhân và lịch của ngày", date_str)
            st.rerun()

if KHO and bo_dem()['cho']:
    st.warning(":material/warning: Vừa mất kết nối với Neon nên có thay đổi chưa được lưu lâu dài. Dữ liệu đang giữ trên máy chủ của app và sẽ tự đẩy lên lại ở lần thao tác kế tiếp.")

# ==========================================
# NẠP DỮ LIỆU THEO NGÀY LÀM VIỆC
# ==========================================
_doi_ngay = 'selected_date' not in st.session_state or st.session_state.selected_date != selected_date
if _doi_ngay: keo_ve(date_str)
if st.session_state.pop('loi_doc', False):
    dung_app("Chưa đọc được dữ liệu của ngày này", "Không kết nối được máy chủ Neon. Dữ liệu không bị ảnh hưởng, vui lòng thử lại sau ít phút.")
_moc_file = {k: mtime(file_ngay(k, date_str)) for k in LOAI_NGAY}
# Phiên khác (người dùng khác) vừa lưu dữ liệu của cùng ngày: nạp lại, tránh ghi đè bằng bản cũ
vua_dong_bo = not _doi_ngay and _moc_file != st.session_state.get('moc_file')
if _doi_ngay or vua_dong_bo:
    st.session_state.selected_date = selected_date
    st.session_state.moc_file = _moc_file
    st.session_state.sched_rev = st.session_state.get('sched_rev', 0) + 1
    st.session_state.unscheduled_logs = []
    for _k in ('nhap_chinh', 'lich_truoc', 'ket_qua_xep', 'loi_khoa'): st.session_state.pop(_k, None)

    if os.path.exists(f"ns_{date_str}.csv"): st.session_state.ns_data = pd.read_csv(f"ns_{date_str}.csv")
    else:
        fb_ns = get_fallback_file('ns', 'csv', selected_date)
        st.session_state.ns_data = pd.read_csv(fb_ns) if fb_ns else get_default_ns()

    st.session_state.ns_data = normalize_ns(st.session_state.ns_data)
    st.session_state.ns_ver = st.session_state.get('ns_ver', 0) + 1

    if os.path.exists(f"may_{date_str}.csv"): st.session_state.may_data = pd.read_csv(f"may_{date_str}.csv")
    else:
        fb_may = get_fallback_file('may', 'csv', selected_date)
        st.session_state.may_data = pd.read_csv(fb_may) if fb_may else get_default_may()
    st.session_state.may_data = normalize_may(st.session_state.may_data)
    st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
    st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1

    if os.path.exists(f"bn_{date_str}.json"):
        with open(f"bn_{date_str}.json", 'r', encoding='utf-8') as f: st.session_state.bn_list = sanitize_bn_list(json.load(f))
    else:
        fb_bn = get_fallback_file('bn', 'json', selected_date)
        st.session_state.bn_list = sanitize_bn_list(doc_json_file(fb_bn, [])) if fb_bn else []
        for bn in st.session_state.bn_list: bn['Kham_Benh'] = selected_date.weekday() < 5

    if os.path.exists(f"sched_{date_str}.json"):
        st.session_state.df_schedule = pd.read_json(f"sched_{date_str}.json", orient='records', dtype={'Ma_BN': str})
        if not st.session_state.df_schedule.empty:
            st.session_state.df_schedule['Start'] = pd.to_datetime(st.session_state.df_schedule['Start'])
            st.session_state.df_schedule['Finish'] = pd.to_datetime(st.session_state.df_schedule['Finish'])
    else:
        st.session_state.pop('df_schedule', None)
        fb_sched = get_fallback_file('sched', 'json', selected_date)
        if fb_sched and len(st.session_state.bn_list) > 0:
            try:
                df_fb = pd.read_json(fb_sched, orient='records', dtype={'Ma_BN': str})
                if not df_fb.empty:
                    for _c in ('Start', 'Finish'): df_fb[_c] = pd.to_datetime(df_fb[_c]).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                    st.session_state.df_schedule = df_fb
            except (ValueError, KeyError): pass

    if _doi_ngay: st.rerun()
    st.toast(":material/sync: Dữ liệu ngày này vừa được một phiên khác cập nhật.")

if 'may_data' not in st.session_state:
    st.session_state.may_data = get_default_may()
st.session_state.may_data = normalize_may(st.session_state.may_data)

# ==========================================
# THANH 4 CHỈ SỐ TỔNG QUAN (KPI CARDS)
# ==========================================
_active_ns_kpi = st.session_state.ns_data[st.session_state.ns_data['Di_Lam'] == True]
_n_bs = int(_active_ns_kpi['Ma_Nhan_Vien'].str.startswith('bs-').sum())
_n_ktv = int(_active_ns_kpi['Ma_Nhan_Vien'].str.startswith('ktv-').sum())
_tot_may = int(st.session_state.may_data['So_Luong'].sum())
_def_may = int(st.session_state.may_data['So_Luong_Mac_Dinh'].sum())
_zero_may = int((st.session_state.may_data['So_Luong'] == 0).sum())
_tot_bn = len(st.session_state.bn_list)
_kham_bn = sum(1 for b in st.session_state.bn_list if b.get('Kham_Benh', True))
_last_set_esc = html_escape(', '.join(sorted(tt_last_set)) or 'Không', quote=True)

st.markdown(f"""
<div class='kpi-grid'>
    <div class='kpi-card kpi-blue'>
        <div class='kpi-label'>{ic('groups')} Nhân sự trực hôm nay</div>
        <div class='kpi-value'>{_n_bs + _n_ktv} người</div>
        <div class='kpi-sub'>{_n_bs} Bác sĩ · {_n_ktv} Kỹ thuật viên</div>
    </div>
    <div class='kpi-card kpi-teal'>
        <div class='kpi-label'>{ic('monitor_heart')} Thiết bị sẵn sàng</div>
        <div class='kpi-value'>{_tot_may} / {_def_may} máy</div>
        <div class='kpi-sub'>{ic('warning') + " " + str(_zero_may) + " loại máy tạm ngưng" if _zero_may > 0 else "Tất cả máy đang hoạt động"}</div>
    </div>
    <div class='kpi-card kpi-amber'>
        <div class='kpi-label'>{ic('bed')} Bệnh nhân điều trị</div>
        <div class='kpi-value'>{_tot_bn} BN</div>
        <div class='kpi-sub'>{_kham_bn} BN có khám · {_tot_bn - _kham_bn} chỉ thủ thuật</div>
    </div>
    <div class='kpi-card kpi-indigo'>
        <div class='kpi-label'>{ic('timer')} Quy tắc xếp lịch</div>
        <div class='kpi-value'>Khám {TG_KHAM}p · Chờ {TG_SAU_KHAM}p</div>
        <div class='kpi-sub'>Xếp sau cùng: {_last_set_esc}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# BẢNG ĐIỀU KHIỂN ADMIN (KHI ĐÃ ĐĂNG NHẬP)
# ==========================================
if 'admin_save_msg' in st.session_state:
    _save_msg = st.session_state.pop('admin_save_msg')
    _c_ok = st.session_state.pop('admin_cloud_ok', None)
    if _c_ok is True:
        st.success(f"{_save_msg} :material/cloud_done: Đã lưu lên Neon.")
    elif _c_ok is False:
        st.warning(f"{_save_msg} :material/warning: Chưa lưu được lên Neon, vui lòng bấm lưu lại sau ít phút.")
    else:
        st.success(_save_msg)

if st.session_state.is_admin:
    with st.container(border=True, key="sec_block_admin"):
        section_header("ADMIN", "CÀI ĐẶT HỆ THỐNG (QUẢN TRỊ VIÊN)", "Admin mới chỉnh sửa được", "#4F46E5", accent="indigo")
        tab_tt, tab_may, tab_rule, tab_tk = st.tabs([
            ":material/stethoscope: Thông số Thủ thuật & Thời gian",
            ":material/monitor_heart: Số lượng Máy",
            ":material/timer: Quy tắc Xếp lịch",
            ":material/manage_accounts: Tài khoản người dùng"
        ])

        with tab_tk:
            if 'tk_msg' in st.session_state: st.success(st.session_state.pop('tk_msg'))
            _sl = None
            try: _sl = KHO.doc_cau_hinh('sao_luu_xong') if KHO and CO_SHEET else None
            except Exception: pass
            if _sl: st.caption(f":material/cloud_done: Bản sao lưu gần nhất trên Google Sheets: {_sl}")
            st.caption("Phải có tài khoản mới vào được app; mọi lần xếp lịch và chỉnh giờ đều ghi tên người làm vào nhật ký. "
                       "Mật khẩu ban đầu **trùng với tên tài khoản**, lần đăng nhập đầu tiên app bắt buộc đổi. App chỉ lưu mật khẩu đã mã hóa một chiều nên admin không xem được, chỉ đặt lại được.")
            col_tk1, col_tk2 = st.columns([1, 1.6])
            with col_tk1:
                with st.form("form_tao_tk", clear_on_submit=True):
                    st.markdown("**:material/person_add: Tạo tài khoản mới**")
                    tk_moi = clean_str(st.text_input("Tên tài khoản", placeholder="vd: bsvy", help="3–30 ký tự: chữ không dấu, số, dấu . _ -")).lower()
                    tk_ten = clean_str(st.text_input("Họ và tên", placeholder="vd: BS. Nguyễn Văn A"))
                    if st.form_submit_button("Tạo tài khoản", type="primary", use_container_width=True):
                        def _tao(users):
                            if not re.fullmatch(r'[a-z0-9._-]{3,30}', tk_moi): return "Tên tài khoản cần 3–30 ký tự, chỉ gồm chữ không dấu, số và . _ -"
                            if not tk_ten: return "Vui lòng nhập họ và tên!"
                            if tk_moi in users or tk_moi == doc_tai_khoan()['admin']['tk'].lower(): return f"Tài khoản '{tk_moi}' đã tồn tại!"
                            users[tk_moi] = {'ten': tk_ten, 'khoa': False, 'tao_luc': now_vn().isoformat(timespec='seconds')}
                            dat_mat_khau(users[tk_moi], tk_moi, True)
                        loi_tk = sua_tai_khoan(_tao)
                        if loi_tk: st.error(loi_tk)
                        else:
                            ghi_nhat_ky("Tạo tài khoản", f"{tk_moi} ({tk_ten})")
                            st.session_state.tk_msg = f":material/check_circle: Đã tạo tài khoản **{tk_moi}**, mật khẩu ban đầu là **{tk_moi}**."
                            st.rerun()
            with col_tk2:
                st.markdown("**:material/list_alt: Danh sách tài khoản**")
                try: ds_tk = doc_tai_khoan()['users']
                except RuntimeError as e: ds_tk = {}; st.error(str(e))
                if not ds_tk: st.info("Chưa có tài khoản nào.")
                else:
                    st.dataframe(pd.DataFrame([{
                        'Tài khoản': k, 'Họ và tên': v['ten'], 'Trạng thái': "Đang khóa" if v.get('khoa') else "Hoạt động",
                        'Mật khẩu': "Mặc định" if v.get('mac_dinh') else "Đã tự đổi", 'Ngày tạo': clean_str(v.get('tao_luc'))[:10]
                    } for k, v in sorted(ds_tk.items())]), hide_index=True, use_container_width=True)
                    tk_chon = st.selectbox("Chọn tài khoản", options=sorted(ds_tk), format_func=lambda k: f"{k} – {ds_tk[k]['ten']}", key="tk_chon")
                    dang_khoa = ds_tk[tk_chon].get('khoa')
                    col_q1, col_q2, col_q3 = st.columns(3)
                    viec_tk = None
                    if col_q1.button(":material/lock_reset: Đặt lại mật khẩu", use_container_width=True, help="Mật khẩu trở về trùng với tên tài khoản"):
                        viec_tk = ("Đặt lại mật khẩu", lambda us: dat_mat_khau(us[tk_chon], tk_chon, True), f":material/check_circle: Mật khẩu của **{tk_chon}** đã trở về mặc định là **{tk_chon}**.")
                    if col_q2.button(":material/lock_open: Mở khóa" if dang_khoa else ":material/lock: Khóa", use_container_width=True):
                        viec_tk = ("Mở khóa tài khoản" if dang_khoa else "Khóa tài khoản", lambda us: us[tk_chon].update(khoa=not dang_khoa), f":material/check_circle: Đã {'mở khóa' if dang_khoa else 'khóa'} tài khoản **{tk_chon}**.")
                    with col_q3.popover(":material/delete: Xóa", use_container_width=True):
                        st.write(f"Xóa hẳn tài khoản **{tk_chon}**? Nhật ký cũ vẫn giữ tên người này.")
                        if st.button("Xác nhận xóa", type="primary", key=f"xoa_tk_{tk_chon}"):
                            viec_tk = ("Xóa tài khoản", lambda us: us.pop(tk_chon) and None, f":material/check_circle: Đã xóa tài khoản **{tk_chon}**.")
                    if viec_tk:
                        loi_tk = sua_tai_khoan(lambda us: viec_tk[1](us) if tk_chon in us else "Tài khoản không còn tồn tại.")
                        if loi_tk: st.error(loi_tk)
                        else:
                            if viec_tk[0] == "Xóa tài khoản": luu_anh(tk_chon, "")
                            ghi_nhat_ky(viec_tk[0], f"{tk_chon} ({ds_tk[tk_chon]['ten']})")
                            st.session_state.tk_msg = viec_tk[2]
                            st.rerun()

        with tab_tt:
            st.caption("Chỉnh sửa thủ thuật, thời gian thao tác, thời gian chờ, người phụ trách, loại máy yêu cầu và tùy chọn **Xếp sau cùng** (ví dụ: Thuỷ châm xếp sau các thủ thuật khác). Mọi thay đổi được lưu làm mặc định lâu dài.")
            may_options = ["Không"] + sorted(list(set(list(MACHINE_DEFAULTS.keys()) + df_thongso['Yeu_Cau_May_Moc'].tolist()) - {"Không", "Không dùng máy", ""}))
            df_ts_edit_view = df_thongso.copy()
            df_ts_edit_view['Tong_Thoi_Gian'] = df_ts_edit_view['Thoi_Gian_Thao_Tac_Phut'] + df_ts_edit_view['Thoi_Gian_Cho_Phut']
            df_ts_edit_view = df_ts_edit_view[['Ma_Thu_Thuat', 'Ten_Thu_Thuat', 'Thoi_Gian_Thao_Tac_Phut', 'Thoi_Gian_Cho_Phut', 'Tong_Thoi_Gian', 'Nguoi_Phu_Trach', 'Yeu_Cau_May_Moc', 'Xep_Cuoi', 'Ghi_Chu']]
            df_ts_edit_view.insert(0, 'STT', range(1, len(df_ts_edit_view) + 1))

            edited_ts = st.data_editor(
                df_ts_edit_view,
                key=f"admin_ts_editor_{st.session_state.get('admin_ver', 0)}",
                num_rows="dynamic",
                hide_index=True,
                use_container_width=True,
                column_config={
                    "STT": st.column_config.NumberColumn("STT", disabled=True, width="small"),
                    "Ma_Thu_Thuat": st.column_config.TextColumn("Mã TT", width="small"),
                    "Ten_Thu_Thuat": st.column_config.TextColumn("Tên Thủ thuật", width="large", required=True),
                    "Thoi_Gian_Thao_Tac_Phut": st.column_config.NumberColumn("Thao tác (phút)", min_value=1, max_value=180, step=1, required=True),
                    "Thoi_Gian_Cho_Phut": st.column_config.NumberColumn("Chờ/Lưu (phút)", min_value=0, max_value=180, step=1, required=True),
                    "Tong_Thoi_Gian": st.column_config.NumberColumn("Tổng (phút)", disabled=True),
                    "Nguoi_Phu_Trach": st.column_config.SelectboxColumn("Phụ trách", options=["BS", "KTV"], required=True),
                    "Yeu_Cau_May_Moc": st.column_config.SelectboxColumn("Yêu cầu máy", options=may_options, required=True),
                    "Xep_Cuoi": st.column_config.CheckboxColumn("Xếp sau cùng?", help="Nếu chọn, thủ thuật này luôn được xếp sau các thủ thuật khác của bệnh nhân"),
                    "Ghi_Chu": st.column_config.TextColumn("Ghi chú"),
                }
            )
            if st.button(":material/save: Lưu cấu hình Thủ thuật", type="primary", key="admin_save_ts"):
                df_clean = normalize_thongso_df(edited_ts.drop(columns=['STT', 'Tong_Thoi_Gian'], errors='ignore'))
                new_cfg = dict(admin_cfg)
                new_cfg["thong_so"] = df_clean.to_dict('records')
                err = save_admin_config(new_cfg, sync_excel=True)
                st.session_state.admin_cfg = new_cfg
                st.session_state.admin_ver = st.session_state.get('admin_ver', 0) + 1
                st.session_state.may_data = normalize_may(st.session_state.may_data, cfg=new_cfg)
                st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                msg = ":material/check_circle: Đã lưu thông số Thủ thuật làm mặc định. Thuật toán sẽ xếp lịch theo cấu hình mới này."
                if err: msg += f" (Lưu ý: không ghi đè được data.xlsx do file đang mở: {err})"
                st.session_state.admin_save_msg = msg
                st.rerun()

        with tab_may:
            st.caption("Cài đặt số lượng máy mặc định của khoa (làm chuẩn lâu dài cho mọi ngày mới và nút Khôi phục mặc định).")
            m_def_rows = [{"Ten_May": k, "So_Luong_Mac_Dinh": int(v)} for k, v in MACHINE_DEFAULTS.items() if k not in ('Không', 'Không dùng máy')]
            df_m_def = pd.DataFrame(m_def_rows)
            df_m_def.insert(0, 'STT', range(1, len(df_m_def) + 1))
            edited_m_def = st.data_editor(
                df_m_def,
                key=f"admin_may_def_editor_{st.session_state.get('admin_ver', 0)}",
                num_rows="dynamic",
                hide_index=True,
                use_container_width=True,
                column_config={
                    "STT": st.column_config.NumberColumn("STT", disabled=True, width="small"),
                    "Ten_May": st.column_config.TextColumn("Tên loại máy", required=True),
                    "So_Luong_Mac_Dinh": st.column_config.NumberColumn("Số lượng mặc định", min_value=0, max_value=100, step=1, required=True),
                }
            )
            col_am1, col_am2 = st.columns(2)
            apply_today = col_am1.checkbox("Áp dụng ngay số lượng mặc định mới cho ngày hôm nay", value=True, key="admin_apply_may_today")
            if col_am2.button(":material/save: Lưu cấu hình Máy mặc định", type="primary", use_container_width=True, key="admin_save_may"):
                new_mach = {}
                for _, r_md in edited_m_def.iterrows():
                    mk = clean_str(r_md.get("Ten_May", ""))
                    if not mk or mk in ('Không', 'Không dùng máy'): continue
                    try: new_mach[mk] = max(0, int(float(r_md.get("So_Luong_Mac_Dinh", 1))))
                    except: new_mach[mk] = 1
                new_cfg = dict(admin_cfg)
                new_cfg["machine_defaults"] = new_mach
                save_admin_config(new_cfg, sync_excel=False)
                st.session_state.admin_cfg = new_cfg
                st.session_state.admin_ver = st.session_state.get('admin_ver', 0) + 1
                if apply_today:
                    cur_may = st.session_state.may_data.copy()
                    for idx_c in cur_may.index:
                        m_name = cur_may.at[idx_c, 'Ten_May']
                        if m_name in new_mach:
                            cur_may.at[idx_c, 'So_Luong'] = new_mach[m_name]
                    st.session_state.may_data = normalize_may(cur_may, cfg=new_cfg)
                    save_may_data_db(st.session_state.may_data, date_str)
                else:
                    st.session_state.may_data = normalize_may(st.session_state.may_data, cfg=new_cfg)
                st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                st.session_state.admin_save_msg = ":material/check_circle: Đã lưu số lượng máy mặc định mới (không tự reset lại)."
                st.rerun()

        with tab_rule:
            col_r1, col_r2 = st.columns(2)
            with col_r1:
                st.markdown("**:material/timer: Quy tắc Thời gian Xếp lịch**")
                in_tg_kham = st.number_input("Thời gian Khám bệnh (phút / BN)", min_value=1, max_value=60, value=TG_KHAM, step=1, key="adm_tg_kham")
                in_tg_sau_kham = st.number_input("Thời gian chờ sau khám bệnh trước khi làm thủ thuật (phút)", min_value=0, max_value=60, value=TG_SAU_KHAM, step=1, key="adm_tg_sau_kham")
                in_tg_buffer = st.number_input("Thời gian chuyển tiếp giữa 2 lượt thủ thuật (phút)", min_value=0, max_value=30, value=TG_BUFFER, step=1, key="adm_tg_buf")
                in_lunch_s = st.text_input("Bắt đầu nghỉ trưa (HH:MM)", value=LUNCH_START, key="adm_ls")
                in_lunch_e = st.text_input("Kết thúc nghỉ trưa (HH:MM)", value=LUNCH_END, key="adm_le")

            with col_r2:
                st.markdown("**:material/schedule: Khung giờ Ca làm việc mặc định**")
                in_sang_s = st.text_input("Ca Sáng — Bắt đầu", value=CA_DEFAULTS["Sáng"][0], key="adm_ss")
                in_sang_e = st.text_input("Ca Sáng — Tan ca", value=CA_DEFAULTS["Sáng"][1], key="adm_se")
                in_chieu_s = st.text_input("Ca Chiều — Bắt đầu", value=CA_DEFAULTS["Chiều"][0], key="adm_cs")
                in_chieu_e = st.text_input("Ca Chiều — Tan ca", value=CA_DEFAULTS["Chiều"][1], key="adm_ce")
                in_ngay_s = st.text_input("Ca Cả ngày — Bắt đầu", value=CA_DEFAULTS["Cả ngày"][0], key="adm_ns")
                in_ngay_e = st.text_input("Ca Cả ngày — Tan ca", value=CA_DEFAULTS["Cả ngày"][1], key="adm_ne")
                in_ot_def = st.text_input("Khung Tăng ca mặc định", value=DEFAULT_OT, key="adm_ot")

            col_rb1, col_rb2 = st.columns([2, 1])
            if col_rb1.button(":material/save: Lưu Quy tắc Thời gian", type="primary", use_container_width=True, key="admin_save_rules"):
                new_rules = {
                    "tg_kham_phut": int(in_tg_kham),
                    "tg_cho_sau_kham_phut": int(in_tg_sau_kham),
                    "tg_nghi_giua_2_bn_phut": int(in_tg_buffer),
                    "lunch_start": parse_time_input(in_lunch_s) or LUNCH_START,
                    "lunch_end": parse_time_input(in_lunch_e) or LUNCH_END,
                    "ca_sang_start": parse_time_input(in_sang_s) or CA_DEFAULTS["Sáng"][0],
                    "ca_sang_end": parse_time_input(in_sang_e) or CA_DEFAULTS["Sáng"][1],
                    "ca_chieu_start": parse_time_input(in_chieu_s) or CA_DEFAULTS["Chiều"][0],
                    "ca_chieu_end": parse_time_input(in_chieu_e) or CA_DEFAULTS["Chiều"][1],
                    "ca_ngay_start": parse_time_input(in_ngay_s) or CA_DEFAULTS["Cả ngày"][0],
                    "ca_ngay_end": parse_time_input(in_ngay_e) or CA_DEFAULTS["Cả ngày"][1],
                    "default_ot": clean_str(in_ot_def) or DEFAULT_OT,
                }
                new_cfg = dict(admin_cfg)
                new_cfg["rules"] = new_rules
                save_admin_config(new_cfg, sync_excel=False)
                st.session_state.admin_cfg = new_cfg
                st.session_state.admin_save_msg = ":material/check_circle: Đã cập nhật Quy tắc thời gian xếp lịch!"
                st.rerun()

            with col_rb2.popover(":material/restart_alt: Khôi phục thông số chuẩn", use_container_width=True):
                st.write("Đưa **toàn bộ** thủ thuật, số máy và quy tắc thời gian về mặc định ban đầu? Các thay đổi admin đã lưu sẽ mất.")
                if st.button("Đồng ý khôi phục", type="primary", use_container_width=True, key="admin_reset_all"):
                    reset_cfg = {
                        "rules": dict(DEFAULT_RULES),
                        "machine_defaults": dict(DEFAULT_MACHINE_CAPS),
                        "thong_so": list(DEFAULT_THONGSO_ROWS),
                    }
                    save_admin_config(reset_cfg, sync_excel=True)
                    st.session_state.admin_cfg = reset_cfg
                    st.session_state.admin_ver = st.session_state.get('admin_ver', 0) + 1
                    st.session_state.may_data = get_default_may(cfg=reset_cfg)
                    st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                    st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                    save_may_data_db(st.session_state.may_data, date_str)
                    st.session_state.admin_save_msg = ":material/check_circle: Đã khôi phục toàn bộ thông số thủ thuật, máy móc và quy tắc thời gian về chuẩn mặc định."
                    st.rerun()

            st.caption(":material/key: Đổi mật khẩu admin: bấm vào tên tài khoản ở góc trên bên phải, mục **Đổi mật khẩu**.")
else:
    with st.expander(":material/menu_book: Tra cứu nhanh Danh mục Thủ thuật & Quy tắc Thời gian"):
        df_ro = df_thongso.copy()
        df_ro['Tổng (phút)'] = df_ro['Thoi_Gian_Thao_Tac_Phut'] + df_ro['Thoi_Gian_Cho_Phut']
        df_ro['Thứ tự'] = df_ro['Xep_Cuoi'].map(lambda x: "Xếp sau các thủ thuật khác" if x else "Bình thường")
        df_ro_view = df_ro[['Ma_Thu_Thuat', 'Ten_Thu_Thuat', 'Thoi_Gian_Thao_Tac_Phut', 'Thoi_Gian_Cho_Phut', 'Tổng (phút)', 'Nguoi_Phu_Trach', 'Yeu_Cau_May_Moc', 'Thứ tự']].rename(
            columns={
                'Ma_Thu_Thuat': 'Mã', 'Ten_Thu_Thuat': 'Tên thủ thuật',
                'Thoi_Gian_Thao_Tac_Phut': 'Thao tác (p)', 'Thoi_Gian_Cho_Phut': 'Chờ (p)',
                'Nguoi_Phu_Trach': 'Phụ trách', 'Yeu_Cau_May_Moc': 'Máy yêu cầu'
            }
        ).reset_index(drop=True)
        df_ro_view.insert(0, 'STT', range(1, len(df_ro_view) + 1))
        st.dataframe(df_ro_view, hide_index=True, use_container_width=True)
        st.caption(f":material/info: Quy tắc: Khám bệnh **{TG_KHAM}p** · Làm thủ thuật sau khám bệnh **{TG_SAU_KHAM}p** · Giãn cách chuyển lượt **{TG_BUFFER}p**. Chỉ tài khoản **Admin** được thay đổi các thông số này.")

# ==========================================
# KHU VỰC 1: QUẢN LÝ NHÂN SỰ (MENU XỔ XUỐNG)
# ==========================================
with st.container(border=True, key="sec_block_01"):
    section_header("01", "CẬP NHẬT NHÂN SỰ LÀM VIỆC", f"{_n_bs} BS · {_n_ktv} KTV đang trực", "#0284C7", accent="blue")

    with st.expander(f":material/groups: Bấm để mở / thu gọn danh sách nhân sự làm việc ({_n_bs} BS · {_n_ktv} KTV đang trực)", expanded=False):
        tab_ns_list, tab_ns_manage = st.tabs([":material/table_view: Bảng phân công nhân sự hôm nay", ":material/manage_accounts: Thêm mới / Xóa nhân sự"])

        with tab_ns_list:
            ns_display = st.session_state.ns_data.copy()
            ns_display.insert(0, 'STT', range(1, len(ns_display) + 1))

            st.caption(f":material/timer: App xếp lịch trong khung **Giờ bắt đầu → Giờ tan ca** (bỏ qua giờ nghỉ trưa {LUNCH_START}–{LUNCH_END} trừ khi cài khung giờ nằm trong giờ trưa hoặc sau 17:00). "
                       f"Đổi 'Ca làm' sẽ tự điền giờ mặc định. Tích **Tăng ca** để dồn ca vượt giờ vào khung tăng ca (Vd: {DEFAULT_OT}).")
            edited_ns = st.data_editor(
                ns_display, key=f"ns_editor_widget_{st.session_state.get('ns_ver', 0)}",
                column_config={
                    "STT": st.column_config.NumberColumn("STT", disabled=True, width="small"),
                    "Di_Lam": st.column_config.CheckboxColumn("Đi làm?", default=True),
                    "Ma_Nhan_Vien": st.column_config.TextColumn("Mã NV", disabled=True),
                    "Ten_Nhan_Vien": st.column_config.TextColumn("Họ và Tên"),
                    "Ca_Lam_Viec": st.column_config.SelectboxColumn("Ca làm", options=["Sáng", "Chiều", "Cả ngày"]),
                    "Gio_Bat_Dau": st.column_config.TextColumn(f"Giờ bắt đầu (Vd: {CA_DEFAULTS['Cả ngày'][0]})"),
                    "Gio_Tan_Ca": st.column_config.TextColumn(f"Giờ tan ca (Vd: {CA_DEFAULTS['Cả ngày'][1]})"),
                    "Tang_Ca": st.column_config.CheckboxColumn("Tăng ca?", default=False),
                    "Gio_Tang_Ca": st.column_config.TextColumn(f"Giờ tăng ca (Vd: {DEFAULT_OT})"),
                    "Ghi_Chu": "Ghi chú"
                }, hide_index=True, use_container_width=True
            )

            edited_ns_clean = edited_ns.drop(columns=['STT']).reset_index(drop=True)
            if not edited_ns_clean.equals(st.session_state.ns_data):
                old_ns = st.session_state.ns_data
                new_ns = edited_ns_clean.copy()
                for i in range(min(len(new_ns), len(old_ns))):
                    ca_new = new_ns.at[i, 'Ca_Lam_Viec']
                    if ca_new != old_ns.at[i, 'Ca_Lam_Viec'] and ca_new in CA_DEFAULTS:
                        new_ns.at[i, 'Gio_Bat_Dau'], new_ns.at[i, 'Gio_Tan_Ca'] = CA_DEFAULTS[ca_new]
                new_ns = normalize_ns(new_ns)
                changed = not new_ns.equals(old_ns)
                need_refresh = not new_ns.astype(str).equals(edited_ns_clean.reindex(columns=new_ns.columns).astype(str))
                if changed:
                    st.session_state.ns_data = new_ns
                    save_ns_data_db(st.session_state.ns_data, date_str)
                if need_refresh: st.session_state.ns_ver = st.session_state.get('ns_ver', 0) + 1
                if changed or need_refresh: st.rerun()

        with tab_ns_manage:
            st.markdown("**:material/person_add: Thêm nhân viên mới**")
            col_n1, col_n2, col_n3 = st.columns([2, 1, 1])
            with col_n1: new_ten = st.text_input("Họ và Tên Nhân viên", key="new_staff_name")
            with col_n2: new_role = st.selectbox("Vai trò", ["Bác sĩ", "Kỹ thuật viên"], key="new_staff_role")
            with col_n3:
                st.write("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("Lưu nhân viên", type="primary"):
                    if new_ten.strip():
                        prefix = "bs" if new_role == "Bác sĩ" else "ktv"
                        _so, _da_co = len(st.session_state.ns_data), set(st.session_state.ns_data['Ma_Nhan_Vien'])
                        while f"{prefix}-{new_ten.split()[-1]}{_so}" in _da_co: _so += 1
                        new_ma = f"{prefix}-{new_ten.split()[-1]}{_so}"
                        new_row = pd.DataFrame([{'Di_Lam': True, 'Ma_Nhan_Vien': new_ma, 'Ten_Nhan_Vien': new_ten, 'Ca_Lam_Viec': 'Cả ngày', 'Gio_Bat_Dau': CA_DEFAULTS['Cả ngày'][0], 'Gio_Tan_Ca': CA_DEFAULTS['Cả ngày'][1], 'Tang_Ca': False, 'Gio_Tang_Ca': '', 'Ghi_Chu': ''}])
                        st.session_state.ns_data = normalize_ns(pd.concat([st.session_state.ns_data, new_row], ignore_index=True))
                        st.session_state.ns_ver = st.session_state.get('ns_ver', 0) + 1
                        save_ns_data_db(st.session_state.ns_data, date_str)
                        st.rerun()

            st.divider()
            st.markdown("**:material/person_remove: Xóa nhân viên**")
            col_d1, col_d2, col_d3 = st.columns([2, 1, 1])
            with col_d1: nv_xoa = st.selectbox("Chọn nhân viên cần xóa:", options=["-- Chọn --"] + st.session_state.ns_data['Ten_Nhan_Vien'].tolist(), key="del_staff_name")
            with col_d2:
                st.write("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("Xóa nhân viên", type="secondary", use_container_width=True):
                    if nv_xoa != "-- Chọn --":
                        st.session_state.ns_data = st.session_state.ns_data[st.session_state.ns_data['Ten_Nhan_Vien'] != nv_xoa].reset_index(drop=True)
                        st.session_state.ns_ver = st.session_state.get('ns_ver', 0) + 1
                        save_ns_data_db(st.session_state.ns_data, date_str)
                        st.rerun()

    for _, r in st.session_state.ns_data[st.session_state.ns_data['Di_Lam'] == True].iterrows():
        if r['Gio_Tan_Ca'] <= r['Gio_Bat_Dau']:
            st.warning(f":material/warning: {chu_md(r['Ten_Nhan_Vien'])}: Giờ tan ca ({r['Gio_Tan_Ca']}) phải sau Giờ bắt đầu ({r['Gio_Bat_Dau']}) — nhân viên này sẽ không được xếp lịch trong giờ.")
        if r['Tang_Ca'] and not parse_time_ranges(r['Gio_Tang_Ca']):
            st.warning(f":material/warning: {chu_md(r['Ten_Nhan_Vien'])}: Giờ tăng ca chưa hợp lệ (Vd đúng: {DEFAULT_OT}).")

    active_staff = st.session_state.ns_data[st.session_state.ns_data['Di_Lam'] == True]
    ktv_list = active_staff[active_staff['Ma_Nhan_Vien'].str.startswith('ktv-')]['Ma_Nhan_Vien'].tolist()
    bs_list = active_staff[active_staff['Ma_Nhan_Vien'].str.startswith('bs-')]['Ma_Nhan_Vien'].tolist()
    ten_nv_dict = dict(zip(st.session_state.ns_data['Ma_Nhan_Vien'], st.session_state.ns_data['Ten_Nhan_Vien']))

    if not ktv_list or not bs_list:
        st.warning(":material/warning: Hệ thống cần ít nhất 1 BS và 1 KTV đánh dấu 'Đi làm' để tiếp tục.")
        st.stop()

# ==========================================
# KHU VỰC 2: QUẢN LÝ BỆNH NHÂN ĐANG ĐIỀU TRỊ
# ==========================================
st.session_state.bn_list = sanitize_bn_list(st.session_state.bn_list)
st.session_state.bn_list.sort(key=lambda x: x.get('Created_At', 0))
bs_all_codes = [c for c in st.session_state.ns_data['Ma_Nhan_Vien'] if str(c).startswith('bs-')]
is_weekend = selected_date.weekday() >= 5
KHAM_LABEL = f":material/stethoscope: Khám bệnh (xếp {TG_KHAM}p khám, làm thủ thuật sau {TG_SAU_KHAM}p)"

def bo_khoa_theo_bs(ma_bn, bs_cu):
    """BN đổi bác sĩ phụ trách: các lượt chỉnh tay đang gắn bác sĩ cũ phải chuyển sang bác sĩ mới khi xếp lại."""
    df = st.session_state.get('df_schedule')
    if df is None or df.empty or 'Chinh_Tay' not in df.columns: return
    chon = (df['Ma_BN'].astype(str) == str(ma_bn)) & (df['Nhan_Vien'].astype(str).str.replace(" (Theo dõi)", "", regex=False) == bs_cu)
    if (df.loc[chon, 'Chinh_Tay'].fillna("").astype(str) != "").any():
        df.loc[chon, 'Chinh_Tay'] = ""
        save_sched_data_db(df[[c for c in COT_LICH if c in df.columns]], date_str)

def build_bn_export_df(bn_list):
    rows = []
    for i, bn in enumerate(bn_list, 1):
        rows.append({
            'STT': i, 'Mã BN': safe_excel_cell(bn['Ma_BN']), 'Tên Bệnh Nhân': safe_excel_cell(bn['Ten_BN']),
            'Bác sĩ phụ trách': safe_excel_cell(ten_nv_dict.get(bn['BS_Kham'], bn['BS_Kham'])), 'Mã BS': safe_excel_cell(bn['BS_Kham']),
            'Thủ thuật (Y lệnh)': safe_excel_cell(bn['Y_Lenh']), 'Thủ thuật ưu tiên': safe_excel_cell(bn.get('Uu_Tien', '')), 'Khám bệnh': 'Có' if bn.get('Kham_Benh', True) else 'Không',
            'Giờ khám': safe_excel_cell(bn.get('Gio_Kham', '')), 'Giờ ra viện': safe_excel_cell(bn.get('Gio_Ra_Vien', ''))
        })
    return pd.DataFrame(rows, columns=['STT', 'Mã BN', 'Tên Bệnh Nhân', 'Bác sĩ phụ trách', 'Mã BS', 'Thủ thuật (Y lệnh)', 'Thủ thuật ưu tiên', 'Khám bệnh', 'Giờ khám', 'Giờ ra viện'])

def resolve_bs(values):
    if not isinstance(values, (list, tuple)): values = [values]
    for value in values:
        v = clean_str(value).replace(" (Theo dõi)", "")
        if not v: continue
        if v in bs_all_codes: return v
        k = norm_key(v)
        for code in bs_all_codes:
            if norm_key(ten_nv_dict.get(code, '')) == k or norm_key(code) == k: return code
    return None

def resolve_y_lenh(value):
    parts = value if isinstance(value, (list, tuple)) else re.split(r'[,;\n]+', clean_str(value))
    found, unknown = [], []
    for p in parts:
        p = clean_str(p)
        if not p: continue
        canon = canonicalize_tt_name(p)
        tt = tt_lookup.get(norm_key(canon))
        if tt:
            if tt not in found: found.append(tt)
        else:
            unknown.append(p)
    return found, unknown

def list_saved_bn_dates():
    result = {}
    for f in os.listdir():
        m = re.match(r'^bn_(\d{4}-\d{2}-\d{2})\.json$', f)
        if m and m.group(1) != date_str:
            try:
                with open(f, 'r', encoding='utf-8') as fh: n = len(json.load(fh))
                if n > 0: result[m.group(1)] = n
            except: pass
    if KHO:
        try: result.update({d: n for d, n in KHO.ngay_co_bn().items() if d != date_str})
        except Exception: pass
    return dict(sorted(result.items(), reverse=True))

def load_bn_of_date(d):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(d)):
        return []
    nd = None
    if KHO:
        try: nd = KHO.doc_mot('bn', d)
        except Exception: pass
    return sanitize_bn_list(json.loads(nd) if nd else doc_json_file(f"bn_{d}.json", []))

def parse_import_excel(uploaded):
    xls = pd.ExcelFile(uploaded)
    sheets = xls.sheet_names
    order = (['Danh_Sach_BN'] if 'Danh_Sach_BN' in sheets else []) + [s for s in sheets if s != 'Danh_Sach_BN']
    for sh in order:
        df = pd.read_excel(xls, sheet_name=sh)
        if df.empty: continue
        cols = {norm_key(c): c for c in df.columns}
        def pick(*aliases):
            for a in aliases:
                if a in cols: return cols[a]
            return None
        c_ma = pick('mabn', 'mabenhnhan')
        c_ten = pick('tenbenhnhan', 'tenbn', 'hoten', 'hovaten', 'benhnhan')
        c_tt = pick('thuthuatylenh', 'ylenh', 'chidinhthuthuat', 'chidinh', 'thuthuat')
        c_nv = pick('nhanvien')
        c_start = pick('batdau')
        if c_ten is None or c_tt is None: continue

        if c_nv and c_start:
            groups = {}
            for _, row in df.iterrows():
                ten = clean_str(row[c_ten]); ma = clean_str(row[c_ma]) if c_ma else ''
                key = ma or ten
                if not key: continue
                g = groups.setdefault(key, {'Ma_BN': ma, 'Ten_BN': ten, 'tasks': [], 'bs_kham': None, 'bs_tt': None})
                task = clean_str(row[c_tt]); nv = clean_str(row[c_nv]).replace(" (Theo dõi)", "")
                if not task or task.endswith(" - Lưu"): continue
                if norm_key(task) == 'khambenh':
                    g['bs_kham'] = nv; continue
                task_canon = canonicalize_tt_name(task)
                if task_canon not in g['tasks']: g['tasks'].append(task_canon)
                tt_name = tt_lookup.get(norm_key(task_canon))
                if tt_name and tt_role.get(tt_name) == 'BS' and not g['bs_tt']: g['bs_tt'] = nv
            raw = []
            for _, g in sorted(groups.items()):
                tasks = sorted(g['tasks'], key=lambda t: danh_sach_thu_thuat.index(tt_lookup[norm_key(t)]) if norm_key(t) in tt_lookup else 999)
                raw.append({'Ma_BN': g['Ma_BN'], 'Ten_BN': g['Ten_BN'], 'BS_Kham': [g['bs_kham'], g['bs_tt']], 'Y_Lenh': tasks})
            return raw, f"Lịch phân công (sheet '{sh}')"

        c_bs_ma = pick('mabs', 'bskham', 'mabacsi')
        c_bs_ten = pick('bacsiphutrach', 'bacsi', 'bacsikham', 'bs')
        c_gk = pick('giokham')
        c_rv = pick('gioravien', 'henve', 'giohenve')
        c_ut = pick('thuthuatuutien', 'uutien')
        raw = []
        for _, row in df.iterrows():
            raw.append({
                'Ma_BN': row[c_ma] if c_ma else '', 'Ten_BN': row[c_ten],
                'BS_Kham': [row[c_bs_ma] if c_bs_ma else None, row[c_bs_ten] if c_bs_ten else None],
                'Y_Lenh': row[c_tt],
                'Gio_Kham': row[c_gk] if c_gk else '', 'Gio_Ra_Vien': row[c_rv] if c_rv else '',
                'Uu_Tien': row[c_ut] if c_ut else ''
            })
        return raw, f"Danh sách bệnh nhân (sheet '{sh}')"
    return [], None

def build_import_candidates(raw_list, keep_times):
    rows, warns = [], []
    for r in raw_list:
        ten = clean_str(r.get('Ten_BN'))
        if not ten: continue
        yl, unknown = resolve_y_lenh(r.get('Y_Lenh', ''))
        if unknown: warns.append(f"**{ten}**: bỏ qua thủ thuật không có trong danh mục: {', '.join(unknown)}")
        if not yl: warns.append(f"**{ten}**: không có thủ thuật hợp lệ → không được chọn.")
        if keep_times and (gio_sai(r.get('Gio_Kham')) or gio_sai(r.get('Gio_Ra_Vien'))): warns.append(f"**{ten}**: giờ khám hoặc giờ ra viện không đọc được nên để trống.")
        bs = resolve_bs(r.get('BS_Kham')) or bs_list[0]
        ut, _ = resolve_y_lenh(r.get('Uu_Tien', ''))
        rows.append({
            'Chon': bool(yl), 'Ma_BN': clean_str(r.get('Ma_BN')), 'Ten_BN': ten,
            'BS_Ten': ten_nv_dict.get(bs, bs), 'Y_Lenh': ", ".join(yl), 'Uu_Tien': ", ".join(t for t in ut if t in yl),
            'Kham_Benh': not is_weekend,
            'Gio_Kham': parse_time_input(r.get('Gio_Kham', '')) if keep_times else "",
            'Gio_Ra_Vien': parse_time_input(r.get('Gio_Ra_Vien', '')) if keep_times else "",
        })
    return pd.DataFrame(rows, columns=['Chon', 'Ma_BN', 'Ten_BN', 'BS_Ten', 'Y_Lenh', 'Uu_Tien', 'Kham_Benh', 'Gio_Kham', 'Gio_Ra_Vien']), warns

def ma_da_dung():
    """Mã BN không được cấp lại: đang có trong danh sách hoặc còn trong lịch (kể cả BN đã ra viện)."""
    ma = {str(b['Ma_BN']) for b in st.session_state.bn_list}
    df = st.session_state.get('df_schedule')
    return ma | (set(df['Ma_BN'].astype(str)) if df is not None and not df.empty else set())

NGUON_NGAY = ":material/calendar_month: Chọn từ ngày đã lưu trong app"
IMPORT_MODE_ADD = ":material/add: Thêm vào danh sách hiện tại"
IMPORT_MODE_REPLACE = ":material/sync: Thay thế toàn bộ danh sách hiện tại"

def do_import(df_sel, mode, skip_dup_name):
    # Chạy trước thân script nên phải tự lấy danh sách mới nhất, phòng phiên khác vừa thêm BN
    nd = st.session_state.get('nguoi_dung')
    try: u = tim_tk(doc_tai_khoan(), nd['tk'])[0] if nd else None
    except RuntimeError: u = nd
    if not u or u.get('khoa') or u.get('phien') != nd.get('phien'): return      # tài khoản vừa bị khóa; thân script sẽ đưa về trang đăng nhập
    if ('ngay', 'bn', date_str) in bo_dem()['cho']: st.session_state.bn_list = sanitize_bn_list(doc_json_file(file_ngay('bn', date_str), []))      # bản chưa kịp đẩy lên Neon
    elif os.path.exists(file_ngay('bn', date_str)): st.session_state.bn_list = load_bn_of_date(date_str)
    bs_name_to_code = {ten_nv_dict.get(c, c): c for c in bs_all_codes}
    base = [] if mode == IMPORT_MODE_REPLACE else list(st.session_state.bn_list)
    names = {norm_key(b['Ten_BN']) for b in base}
    codes = {str(b['Ma_BN']) for b in base}
    now_ts = datetime.now().timestamp()
    added, dups = 0, []
    for _, r in df_sel.iterrows():
        ten, yl = clean_str(r['Ten_BN']), clean_str(r['Y_Lenh'])
        if not ten or not yl: continue
        ma = clean_str(r['Ma_BN'])
        if (ma and ma in codes) or (skip_dup_name and norm_key(ten) in names):
            dups.append(ten); continue
        if not ma: ma = gen_ma_bn(codes | ma_da_dung())
        base.append({
            "Ma_BN": ma, "Ten_BN": ten, "BS_Kham": bs_name_to_code.get(r['BS_Ten'], bs_list[0]),
            "Y_Lenh": yl, "Created_At": now_ts + added * 0.001,
            "Gio_Ra_Vien": parse_time_input(r['Gio_Ra_Vien']), "Gio_Kham": parse_time_input(r['Gio_Kham']),
            "Kham_Benh": to_bool(r['Kham_Benh'], default=not is_weekend),
            "Uu_Tien": clean_str(r.get('Uu_Tien', ''))
        })
        names.add(norm_key(ten)); codes.add(ma); added += 1
    st.session_state.bn_list = sanitize_bn_list(base)
    save_bn_data_db(st.session_state.bn_list, date_str)
    st.session_state.import_open = False
    msg = f":material/check_circle: Đã nhập {added} bệnh nhân vào ngày {selected_date.strftime('%d/%m/%Y')}."
    if dups: msg += f" Bỏ qua {len(dups)} BN đã có sẵn: {', '.join(dups)}."
    st.session_state.import_msg = msg

with st.container(border=True, key="sec_block_02"):
    section_header("02", "QUẢN LÝ BỆNH NHÂN ĐANG ĐIỀU TRỊ", f"{len(st.session_state.bn_list)} bệnh nhân", "#D97706", accent="amber")

    if 'import_msg' in st.session_state:
        st.success(chu_md(st.session_state.pop('import_msg')))

    col_form, col_table = st.columns([1, 1.55])
    with col_form:
        st.markdown("#### :material/person_add: Thêm Bệnh Nhân Mới")
        with st.container(border=True):
            with st.form("form_nhap_bn", clear_on_submit=True):
                ten_bn = st.text_input("Tên Bệnh Nhân (Bắt buộc)")

                col_b1, col_b2 = st.columns(2)
                with col_b1: gio_kham = st.text_input("Giờ khám (Nếu có)")
                with col_b2: gio_ra_vien = st.text_input("Giờ ra viện (Nếu có)")

                bs_kham = st.selectbox("Bác sĩ phụ trách", options=bs_list, format_func=lambda x: ten_nv_dict.get(x, x))
                kham_benh = st.checkbox(KHAM_LABEL, value=not is_weekend,
                                        help="Bỏ chọn nếu BN chỉ làm thủ thuật theo y lệnh đã có (VD: Thứ 7, Chủ nhật).")
                if is_weekend: st.caption(f":material/info: {WEEKDAY_VN[selected_date.weekday()]}: mặc định KHÔNG khám, chỉ làm thủ thuật theo y lệnh cũ.")
                y_lenh_chon = st.multiselect("Chỉ định Thủ thuật", options=danh_sach_thu_thuat)
                uu_tien_chon = st.multiselect(":material/star: Thủ thuật ưu tiên (xếp trước, trong giờ hành chính)", options=danh_sach_thu_thuat,
                                              help="Thủ thuật ưu tiên chưa có trong 'Chỉ định Thủ thuật' sẽ được tự thêm vào y lệnh.")

                if st.form_submit_button("Lập Hồ Sơ", type="primary", use_container_width=True):
                    y_lenh_chon = y_lenh_chon + [t for t in uu_tien_chon if t not in y_lenh_chon]
                    if ten_bn.strip() == "": st.error("Vui lòng nhập tên Bệnh nhân!")
                    elif not y_lenh_chon: st.error("Vui lòng chọn ít nhất 1 thủ thuật!")
                    elif gio_sai(gio_kham) or gio_sai(gio_ra_vien): st.error(LOI_GIO)
                    else:
                        ma_bn = gen_ma_bn(ma_da_dung())
                        st.session_state.bn_list.append({
                            "Ma_BN": ma_bn, "Ten_BN": ten_bn, "BS_Kham": bs_kham,
                            "Y_Lenh": ", ".join(y_lenh_chon), "Created_At": datetime.now().timestamp(),
                            "Gio_Ra_Vien": parse_time_input(gio_ra_vien),
                            "Gio_Kham": parse_time_input(gio_kham),
                            "Kham_Benh": bool(kham_benh),
                            "Uu_Tien": ", ".join(uu_tien_chon)
                        })
                        save_bn_data_db(st.session_state.bn_list, date_str)
                        st.success(f"Đã lập hồ sơ: {chu_md(ten_bn)} (Mã: {ma_bn})")
                        st.rerun()

    with col_table:
        st.markdown("#### :material/list_alt: Bệnh Nhân Đang Nằm Viện")
        with st.container(border=True):
            if len(st.session_state.bn_list) > 0:
                df_hienthi = pd.DataFrame(st.session_state.bn_list)
                if 'Uu_Tien' not in df_hienthi.columns: df_hienthi['Uu_Tien'] = ""
                df_hienthi['BS_Kham'] = df_hienthi['BS_Kham'].map(lambda x: ten_nv_dict.get(x, x))
                df_hienthi.insert(0, 'STT', range(1, len(df_hienthi) + 1))
                st.dataframe(df_hienthi[['STT', 'Ma_BN', 'Ten_BN', 'Kham_Benh', 'Gio_Kham', 'Gio_Ra_Vien', 'BS_Kham', 'Y_Lenh', 'Uu_Tien']].rename(columns={'Ma_BN': 'Mã BN', 'Ten_BN': 'Tên BN', 'BS_Kham': 'BS khám', 'Y_Lenh': 'Y lệnh', 'Gio_Ra_Vien': 'Hẹn về', 'Gio_Kham': 'Giờ khám', 'Uu_Tien': 'Ưu tiên'}),
                             column_config={"Kham_Benh": st.column_config.CheckboxColumn("Khám")},
                             hide_index=True, use_container_width=True, height=220)

                n_kham = sum(1 for b in st.session_state.bn_list if b.get('Kham_Benh', True))
                st.caption(f":material/stethoscope: Có khám: **{n_kham}** BN · Chỉ làm thủ thuật: **{len(st.session_state.bn_list) - n_kham}** BN")
                col_k1, col_k2, col_k3 = st.columns(3)
                if col_k1.button(":material/stethoscope: Tất cả CÓ khám", use_container_width=True):
                    for b in st.session_state.bn_list: b['Kham_Benh'] = True
                    save_bn_data_db(st.session_state.bn_list, date_str)
                    st.rerun()
                if col_k2.button(":material/block: Tất cả KHÔNG khám", use_container_width=True):
                    for b in st.session_state.bn_list: b['Kham_Benh'] = False
                    save_bn_data_db(st.session_state.bn_list, date_str)
                    st.rerun()
                buf_bn = io.BytesIO()
                with pd.ExcelWriter(buf_bn, engine='openpyxl') as writer: build_bn_export_df(st.session_state.bn_list).to_excel(writer, index=False, sheet_name='Danh_Sach_BN')
                col_k3.download_button(":material/download: Xuất DS BN", data=buf_bn.getvalue(), file_name=f"DanhSach_BN_{selected_date.strftime('%d%m%Y')}.xlsx", use_container_width=True)

                with st.expander(":material/edit: Điều chỉnh Y Lệnh, Ưu tiên hoặc Cho Ra Viện"):
                    _bn_labels = [f"{b['Ma_BN']} - {b['Ten_BN']}" for b in st.session_state.bn_list]
                    edit_idx = st.selectbox(":material/search: Chọn Bệnh nhân:", options=range(len(_bn_labels)), format_func=lambda i, lbls=_bn_labels: lbls[i])
                    selected_bn = st.session_state.bn_list[edit_idx]
                    # Khóa ô nhập theo đúng BN và nội dung hồ sơ, để phần sửa dở của BN này không hiện sang BN khác
                    _ke = hashlib.md5(json.dumps(selected_bn, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:12]
                    current_yl = [t.strip() for t in selected_bn['Y_Lenh'].split(",") if t.strip() in danh_sach_thu_thuat]

                    col_e1, col_e2 = st.columns(2)
                    with col_e1:
                        edit_ten = st.text_input("Sửa Tên BN:", value=selected_bn['Ten_BN'], key=f"edit_ten_{_ke}")
                        edit_bs = st.selectbox("Đổi BS phụ trách:", options=bs_list, format_func=lambda x: ten_nv_dict.get(x, x), index=bs_list.index(selected_bn['BS_Kham']) if selected_bn['BS_Kham'] in bs_list else 0, key=f"edit_bs_{_ke}")
                    with col_e2:
                        edit_gk = st.text_input("Giờ khám mới:", value=selected_bn.get('Gio_Kham', ''), key=f"edit_gk_{_ke}")
                        edit_rv = st.text_input("Giờ ra viện mới:", value=selected_bn.get('Gio_Ra_Vien', ''), key=f"edit_rv_{_ke}")

                    edit_kb = st.checkbox(KHAM_LABEL, value=selected_bn.get('Kham_Benh', True), key=f"edit_kb_{_ke}")
                    edit_yl = st.multiselect("Thêm/Bớt Thủ thuật:", options=danh_sach_thu_thuat, default=current_yl, key=f"edit_yl_{_ke}")
                    cur_ut = get_uu_tien(selected_bn)
                    edit_ut = st.multiselect(":material/star: Thủ thuật ưu tiên (xếp trước, trong giờ hành chính):", options=edit_yl,
                                             default=[t for t in edit_yl if t in cur_ut], key=f"edit_ut_{_ke}_{abs(hash(tuple(edit_yl)))}")

                    col_btn1, col_btn2 = st.columns(2)
                    bam_luu = col_btn1.button(":material/save: Cập nhật", type="primary", use_container_width=True)
                    bam_ra = col_btn2.button(":material/door_open: Ra viện", type="secondary", use_container_width=True)
                    if vua_dong_bo and (bam_luu or bam_ra):
                        st.warning("Danh sách vừa được một phiên khác cập nhật. Vui lòng kiểm tra lại bệnh nhân đang chọn rồi bấm lần nữa.")
                    elif bam_luu and not edit_ten.strip(): st.error("Vui lòng nhập tên Bệnh nhân!")
                    elif bam_luu and (gio_sai(edit_gk) or gio_sai(edit_rv)): st.error(LOI_GIO)
                    elif bam_luu:
                        if edit_bs != selected_bn['BS_Kham']: bo_khoa_theo_bs(selected_bn['Ma_BN'], selected_bn['BS_Kham'])
                        st.session_state.bn_list[edit_idx]['Ten_BN'] = edit_ten
                        st.session_state.bn_list[edit_idx]['BS_Kham'] = edit_bs
                        st.session_state.bn_list[edit_idx]['Y_Lenh'] = ", ".join(edit_yl)
                        st.session_state.bn_list[edit_idx]['Uu_Tien'] = ", ".join(t for t in edit_ut if t in edit_yl)
                        st.session_state.bn_list[edit_idx]['Gio_Kham'] = parse_time_input(edit_gk)
                        st.session_state.bn_list[edit_idx]['Gio_Ra_Vien'] = parse_time_input(edit_rv)
                        st.session_state.bn_list[edit_idx]['Kham_Benh'] = bool(edit_kb)
                        save_bn_data_db(st.session_state.bn_list, date_str)
                        st.rerun()
                    elif bam_ra:
                        st.session_state.bn_list.pop(edit_idx)
                        save_bn_data_db(st.session_state.bn_list, date_str)
                        st.rerun()
            else:
                st.info("Khoa hiện không có bệnh nhân.")

    if st.toggle(":material/upload_file: Nhập danh sách bệnh nhân từ ngày khác / file Excel", key="import_open"):
        with st.container(border=True):
            src = st.radio("Nguồn dữ liệu:", [NGUON_NGAY, ":material/description: Từ file Excel"], horizontal=True, key="import_src")
            keep_times = st.checkbox("Giữ lại Giờ khám / Giờ ra viện của ngày cũ", value=False, key="import_keep_times")
            raw_list, src_key, warns = [], None, []

            if src == NGUON_NGAY:
                saved = list_saved_bn_dates()
                if not saved:
                    st.info(f"Chưa có ngày nào được lưu (app giữ dữ liệu trong {DATA_RETENTION_DAYS} ngày gần nhất). Hãy dùng tuỳ chọn 'Từ file Excel'.")
                else:
                    d_sel = st.selectbox("Chọn ngày nguồn:", options=list(saved.keys()), key="import_src_date",
                                         format_func=lambda d: f"{WEEKDAY_VN[datetime.strptime(d, '%Y-%m-%d').weekday()]}, {datetime.strptime(d, '%Y-%m-%d').strftime('%d/%m/%Y')} — {saved[d]} BN")
                    raw_list = load_bn_of_date(d_sel)
                    for r in raw_list: r['BS_Kham'] = [r.get('BS_Kham')]
                    src_key = f"d{d_sel}"
            else:
                up = st.file_uploader("Chọn file Excel (file 'Xuất DS BN', file Lịch phân công đã tải xuống, hoặc danh sách tự soạn có cột 'Tên Bệnh Nhân' và 'Thủ thuật')", type=['xlsx'], key="import_file")
                if up is not None:
                    try:
                        raw_list, fmt = parse_import_excel(up)
                        if fmt: st.caption(f":material/description: Nhận dạng file: **{fmt}**")
                        else: st.error("Không tìm thấy cột 'Tên Bệnh Nhân' và 'Thủ thuật' trong file.")
                    except Exception as e:
                        st.error(f"Không đọc được file Excel: {e}")
                    src_key = f"f{up.name}_{up.size}"

            if raw_list:
                df_cand, warns = build_import_candidates(raw_list, keep_times)
                if warns:
                    with st.expander(f":material/warning: {len(warns)} cảnh báo khi đọc dữ liệu"):
                        for w in warns: st.markdown(f"- {chu_md(w)}")
                st.caption(f"Đánh dấu/bỏ chọn BN cần nhập. Cột 'Khám bệnh' đã đặt sẵn theo {WEEKDAY_VN[selected_date.weekday()]} "
                           f"({'không khám' if is_weekend else 'có khám'}), có thể sửa từng dòng. Y lệnh có thể chỉnh lại sau khi nhập.")
                df_cand_view = df_cand.copy()
                df_cand_view.insert(0, 'STT', range(1, len(df_cand_view) + 1))
                edited_cand = st.data_editor(
                    df_cand_view, key=f"import_editor_{src_key}_{keep_times}_{date_str}", hide_index=True, use_container_width=True, num_rows="fixed",
                    column_config={
                        "STT": st.column_config.NumberColumn("STT", disabled=True, width="small"),
                        "Chon": st.column_config.CheckboxColumn("Chọn"),
                        "Ma_BN": st.column_config.TextColumn("Mã BN", disabled=True),
                        "Ten_BN": st.column_config.TextColumn("Tên BN"),
                        "BS_Ten": st.column_config.SelectboxColumn("BS phụ trách", options=[ten_nv_dict.get(c, c) for c in bs_all_codes], required=True),
                        "Y_Lenh": st.column_config.TextColumn("Thủ thuật", disabled=True),
                        "Uu_Tien": st.column_config.TextColumn("Ưu tiên", disabled=True),
                        "Kham_Benh": st.column_config.CheckboxColumn("Khám bệnh"),
                        "Gio_Kham": st.column_config.TextColumn("Giờ khám"),
                        "Gio_Ra_Vien": st.column_config.TextColumn("Giờ ra viện"),
                    })
                df_sel = edited_cand[edited_cand['Chon'] == True]

                col_i1, col_i2 = st.columns([2, 1])
                with col_i1:
                    mode = st.radio("Cách nhập:", [IMPORT_MODE_ADD, IMPORT_MODE_REPLACE], horizontal=True, key="import_mode")
                    skip_dup = st.checkbox("Bỏ qua BN trùng tên với danh sách hiện tại", value=True, key="import_skip_dup")
                with col_i2:
                    st.write("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                    st.button(f":material/check_circle: Nhập {len(df_sel)} BN đã chọn", type="primary", use_container_width=True,
                              disabled=len(df_sel) == 0, on_click=do_import, args=(df_sel, mode, skip_dup))

# ==========================================
# KHU VỰC 3: THUẬT TOÁN QUÉT KHE THỜI GIAN & KẾT QUẢ
# ==========================================
def gop_khoang(ivs):
    out = []
    for a, b in sorted(ivs):
        if out and a <= out[-1][1]: out[-1] = (out[-1][0], max(out[-1][1], b))
        else: out.append((a, b))
    return out

def giao_khoang(A, B):
    return gop_khoang([(max(a1, a2), min(b1, b2)) for a1, b1 in A for a2, b2 in B if max(a1, a2) < min(b1, b2)])

def fmt_ivs(ivs):
    return ", ".join(f"{xl.gio(a)}-{xl.gio(b)}" for a, b in ivs) or "chưa cài đặt"

def khung_nhan_vien(staff_df):
    """Giờ làm của từng nhân viên (phút trong ngày): trong ca, ca + tăng ca, phần thuộc giờ hành chính."""
    trua_s, trua_e = xl.phut(LUNCH_START), xl.phut(LUNCH_END)
    hc = [(xl.phut(a), xl.phut(b)) for a, b in HC_RANGES]
    ca, ca_tc, co_tc = {}, {}, set()
    for _, row in staff_df.iterrows():
        nv = row['Ma_Nhan_Vien']
        d_s, d_e = CA_DEFAULTS.get(row.get('Ca_Lam_Viec', 'Cả ngày'), CA_DEFAULTS['Cả ngày'])
        bd = xl.phut(parse_time_input(row.get('Gio_Bat_Dau', '')) or d_s)
        kt = xl.phut(parse_time_input(row.get('Gio_Tan_Ca', '')) or d_e)
        if kt <= bd: ca[nv] = []
        elif bd < trua_s and kt > trua_e: ca[nv] = [(bd, trua_s), (trua_e, kt)]
        else: ca[nv] = [(bd, kt)]
        tc = []
        if to_bool(row.get('Tang_Ca', False), False):
            tc = [(xl.phut(a), xl.phut(b)) for a, b in parse_time_ranges(row.get('Gio_Tang_Ca', '') or DEFAULT_OT)]
            if tc: co_tc.add(nv)
        ca_tc[nv] = gop_khoang(ca[nv] + tc)
    return ca, ca_tc, {nv: giao_khoang(v, hc) for nv, v in ca.items()}, co_tc

def phut_hoac_none(v):
    g = parse_time_input(clean_str(v))
    return xl.phut(g) if g else None

def tao_boi_canh():
    """Gom dữ liệu của ngày đang chọn cho lõi xếp lịch."""
    ca, ca_tc, ca_hc, co_tc = khung_nhan_vien(active_staff)
    so_may = {k: max(0, int(v)) for k, v in MACHINE_DEFAULTS.items()}
    so_may.update({clean_str(m['Ten_May']): max(0, int(m['So_Luong'])) for _, m in st.session_state.may_data.iterrows()})
    dm = {}
    for _, t in df_thongso.iterrows():
        may = clean_str(t['Yeu_Cau_May_Moc'])
        dm[t['Ten_Thu_Thuat']] = {
            'tt': int(t['Thoi_Gian_Thao_Tac_Phut']), 'cho': int(t['Thoi_Gian_Cho_Phut']), 'vai': t['Nguoi_Phu_Trach'],
            'may': '' if may in xl.KHONG_MAY else may, 'cuoi': t['Ten_Thu_Thuat'] in tt_last_set}
    bn = {str(b['Ma_BN']): {
        'ten': b['Ten_BN'], 'bs': b['BS_Kham'] if b['BS_Kham'] in bs_list else bs_list[0],
        'y_lenh': [t.strip() for t in b['Y_Lenh'].split(",") if t.strip()], 'uu_tien': get_uu_tien(b),
        'kham': bool(b.get('Kham_Benh', True)), 'gio_kham': phut_hoac_none(b.get('Gio_Kham')),
        'gio_rv': phut_hoac_none(b.get('Gio_Ra_Vien')), 'tao': float(b.get('Created_At') or 0)
    } for b in st.session_state.bn_list}
    return xl.BoiCanh(bn, dm, bs_list, ktv_list, ca, ca_tc, ca_hc, co_tc, so_may, TG_KHAM, TG_SAU_KHAM, TG_BUFFER, ten_nv_dict)

def lich_sang_luot(df, bc):
    """Bảng lịch đã lưu -> danh sách lượt (gộp phần thao tác và phần 'Lưu' của cùng một thủ thuật)."""
    if df is None or df.empty: return []
    def viec_goc(r):
        v = clean_str(r.get('Base_Task')) or clean_str(r.get('Task')).removesuffix(" - Lưu")
        return v if v == xl.KHAM else canonicalize_tt_name(v)
    phut_cua = lambda t: t.hour * 60 + t.minute
    luot, theo_doi = {}, {}
    for r in df.to_dict('records'):
        khoa = (str(r['Ma_BN']), viec_goc(r))
        bd, kt = pd.to_datetime(r['Start']), pd.to_datetime(r['Finish'])
        dai = int(round((kt - bd).total_seconds() / 60))
        if clean_str(r.get('Loai_Thoi_Gian')) == "Theo dõi":
            theo_doi[khoa] = dai
            continue
        if khoa in luot: continue
        p = bc.dm.get(khoa[1], {})
        so = re.search(r'(\d+)$', clean_str(r.get('Task'))) if clean_str(r.get('Task')).startswith("Hồng ngoại") else None
        try: may_so = int(float(r.get('May_So')))
        except (TypeError, ValueError): may_so = int(so.group(1)) if so else 0
        hen = clean_str(r.get('Gio_Hen'))
        luot[khoa] = xl.Luot(
            khoa[0], khoa[1], clean_str(r['Nhan_Vien']).replace(" (Theo dõi)", ""), phut_cua(bd), dai, 0,
            p.get('may', ''), p.get('cuoi', False), bc.bn.get(khoa[0], {}).get('ten') or clean_str(r.get('Ten_BN')), may_so,
            clean_str(r.get('Chinh_Tay')), clean_str(r.get('Thay_Doi')), clean_str(r.get('Gio_Cu')),
            '' if hen == '-' else (parse_time_input(hen) or None))
    for khoa, dai in theo_doi.items():
        if khoa in luot: luot[khoa].cho = dai
    return list(luot.values())

def danh_so_may(luot, bc):
    """Gắn số máy hồng ngoại để hiển thị; giữ số cũ khi máy đó còn trống."""
    nhom = {}
    for l in luot:
        if is_hong_ngoai_job(l.may, l.viec): nhom.setdefault(l.may, []).append(l)
    for may, ds in nhom.items():
        n = max(1, bc.so_may.get(may, 1))
        def xep(ds_tt, giu_so):
            ban = {i: [] for i in range(1, n + 1)}
            for l in ds_tt:
                trong = [i for i in ban if all(l.kt <= o.bd or o.kt <= l.bd for o in ban[i])]
                if not trong and giu_so: return False
                l.may_so = l.may_so if giu_so and l.may_so in trong else (trong[0] if trong else n)
                ban[l.may_so].append(l)
            return True
        if not xep(sorted(ds, key=lambda l: (not l.may_so, l.bd)), True): xep(sorted(ds, key=lambda l: l.bd), False)

def luot_sang_lich(luot, bc):
    danh_so_may(luot, bc)
    dau_ngay, rows = datetime.combine(selected_date, datetime.min.time()), []
    for l in sorted(luot, key=lambda l: (l.bd, l.ma_bn)):
        ten = f"Hồng ngoại {l.may_so}" if is_hong_ngoai_job(l.may, l.viec) else l.viec
        chung = dict(Base_Task=l.viec, Ma_BN=l.ma_bn, Ten_BN=l.ten_bn, Thay_Doi=l.thay_doi, Gio_Cu=l.gio_cu,
                     Tang_Ca="Tăng ca" if l.nv in bc.co_tc and not xl.nam_trong(bc.ca.get(l.nv, ()), l.bd, l.kt) else "",
                     Uu_Tien="Ưu tiên" if bc.uu_tien(l) else "", Chinh_Tay=l.chinh_tay, May_So=l.may_so,
                     Gio_Hen='' if l.viec != xl.KHAM or l.hen is None else (l.hen or '-'))
        moc = [dau_ngay + timedelta(minutes=x) for x in (l.bd, l.kt_tt, l.kt)]
        rows.append(dict(Task=ten, Loai_Thoi_Gian="Thực hiện", Nhan_Vien=l.nv, Ten_NV_Full=bc.nv_ten(l.nv), Start=moc[0], Finish=moc[1], **chung))
        if l.cho > 0:
            rows.append(dict(Task=f"{ten} - Lưu", Loai_Thoi_Gian="Theo dõi", Nhan_Vien=f"{l.nv} (Theo dõi)",
                             Ten_NV_Full=f"{bc.nv_ten(l.nv)} (Theo dõi)", Start=moc[1], Finish=moc[2], **chung))
    return pd.DataFrame(rows, columns=COT_LICH)

def luu_lich(luot, bc):
    """Lưu lịch của ngày. Lần đầu lưu thì chốt luôn BN, nhân sự, máy đang chép từ ngày trước."""
    df = luot_sang_lich(luot, bc)
    for loai, luu, du_lieu in (('bn', save_bn_data_db, st.session_state.bn_list), ('ns', save_ns_data_db, st.session_state.ns_data), ('may', save_may_data_db, st.session_state.may_data)):
        if not os.path.exists(file_ngay(loai, date_str)): luu(du_lieu, date_str)
    st.session_state.df_schedule = df
    st.session_state.sched_rev = st.session_state.get('sched_rev', 0) + 1
    st.session_state.pop('nhap_chinh', None)
    save_sched_data_db(df, date_str)

def mo_ta_loi(loi, bc):
    """Diễn giải vì sao từng lượt không xếp được và nên làm gì."""
    kq, cho_kham = [], {}
    for ma, viec, ma_loi in loi:
        b = bc.bn[ma]
        ten_bs = ten_nv_dict.get(b['bs'], b['bs'])
        if ma_loi == 'cho_kham':
            cho_kham.setdefault(ma, []).append(viec)
            continue
        if ma_loi == 'kham':
            kq.append(f":material/cancel: **{b['ten']}**: Không kịp xếp 'Khám bệnh' trong khung giờ làm việc ({fmt_ivs(bc.ca_tc.get(b['bs'], []))}) của Bác sĩ {ten_bs}. Hãy kéo dài giờ làm (Giờ tan ca / Tăng ca) hoặc đổi bác sĩ.")
            continue
        if ma_loi == 'chinh_tay':
            kq.append(f":material/cancel: **{b['ten']}**: Không còn chỗ cho '{viec}' trước thủ thuật xếp cuối đã được chỉnh giờ bằng tay. Hãy dời thủ thuật xếp cuối đó muộn hơn.")
            continue
        p = bc.dm[viec]
        sao, khung = ("thủ thuật ưu tiên ", bc.ca_hc) if ma_loi == 'hc' else ("", bc.ca_tc)
        if p['may'] and bc.so_may.get(p['may'], 1) <= 0:
            kq.append(f":material/cancel: **{b['ten']}**: Không thể xếp {sao}'{viec}' do **{p['may']}** có số lượng = 0 (đang ngưng hoạt động). Vui lòng điều chỉnh số lượng máy.")
            continue
        ai = f"Bác sĩ {ten_bs} ({fmt_ivs(khung.get(b['bs'], []))})" if p['vai'] == 'BS' else "đội ngũ KTV"
        may = f", tăng số lượng {p['may']} (hiện có {bc.so_may.get(p['may'], 1)} máy)" if p['may'] else ""
        kq.append(f":material/cancel: **{b['ten']}**: Không còn chỗ cho {sao}'{viec}' trong {'giờ hành chính' if ma_loi == 'hc' else 'khung giờ làm việc'} của {ai}. Hãy kéo dài giờ làm, thêm nhân viên{may} hoặc bấm **Xếp lại lịch mới**.")
    for ma, ds in cho_kham.items():
        kq.append(f":material/cancel: **{bc.bn[ma]['ten']}**: Chưa xếp {len(ds)} thủ thuật ({', '.join(ds)}) vì chưa có giờ khám.")
    return kq

def tien_hanh_xep(lam_moi):
    bc = tao_boi_canh()
    cu = lich_sang_luot(st.session_state.get('df_schedule'), bc)
    kq = xl.xep_moi(bc, cu) if lam_moi else xl.xep_giu_lich(bc, cu)
    tb, ket_thuc = xl.thong_ke(kq.luot)
    if lam_moi:
        tb_cu, kt_cu = xl.thong_ke(cu)
        dong = f"Đã xếp lại mới {len(kq.luot)} lượt cho {len(bc.bn)} BN. Mỗi BN ở khoa trung bình {tb:.0f} phút, lượt cuối xong lúc {xl.gio(ket_thuc)}"
        if cu: dong += f" (lịch trước: {tb_cu:.0f} phút, {xl.gio(kt_cu)})"
        st.session_state.lich_truoc = st.session_state.df_schedule.copy() if cu else None
    else:
        dong = f"Giữ nguyên {kq.giu} lượt cũ, thêm {kq.moi} lượt mới, phải đổi {kq.doi} lượt cũ" if cu else f"Đã xếp {len(kq.luot)} lượt cho {len(bc.bn)} BN"
        st.session_state.lich_truoc = None
    if kq.loi: dong += f"; {len(kq.loi)} lượt chưa xếp được"
    luu_lich(kq.luot, bc)
    st.session_state.unscheduled_logs = mo_ta_loi(kq.loi, bc)
    st.session_state.loi_khoa = {(ma, viec) for ma, viec, _ in kq.loi}
    st.session_state.ket_qua_xep = dong + "."
    ghi_nhat_ky("Xếp lại lịch mới" if lam_moi else "Xếp lịch (giữ lịch cũ)", dong, date_str)

HANH_DONG_LICH = ("Xếp lịch (giữ lịch cũ)", "Xếp lại lịch mới", "Khôi phục lịch trước", "Chỉnh giờ", "Xử lý xung đột")

with st.container(border=True, key="sec_block_03"):
    section_header("03", "XẾP LỊCH", f"Khám {TG_KHAM}p · Chờ sau khám {TG_SAU_KHAM}p · Xếp cuối: {', '.join(sorted(tt_last_set)) or 'Không'}", "#059669", accent="emerald")

    col_x1, col_x2 = st.columns([2, 1])
    bam_xep = col_x1.button(":material/event_available: TIẾN HÀNH XẾP LỊCH", type="primary", use_container_width=True,
                            help="Giữ nguyên khung giờ đã xếp, chỉ xếp thêm phần mới và dời lượt nào không còn hợp lệ.")
    bam_moi = col_x2.button(":material/autorenew: Xếp lại lịch mới", use_container_width=True,
                            help="Bỏ lịch cũ, tính lại từ đầu để BN ít phải chờ hơn. Giờ của hầu hết BN sẽ thay đổi.")
    st.caption("**Tiến hành xếp lịch** giữ nguyên giờ của BN cũ. **Xếp lại lịch mới** bỏ lịch cũ và tính lại toàn bộ cho gọn hơn.")

    _la = [(b['Ten_BN'], [v for v in b['Y_Lenh'].split(", ") if v and v not in ma_thu_thuat_dict]) for b in st.session_state.bn_list]
    _la = [f"**{ten}**: {', '.join(ds)}" for ten, ds in _la if ds]
    if _la:
        st.warning(f":material/warning: {len(_la)} BN có y lệnh không còn trong danh mục thủ thuật nên **không được xếp lịch**. Hãy chọn lại thủ thuật cho BN, hoặc nhờ admin thêm lại đúng tên cũ vào danh mục.")
        for x in _la[:8]: st.markdown(f"- {chu_md(x)}")
        if len(_la) > 8: st.caption(f"... và {len(_la) - 8} BN khác.")

    if (bam_xep or bam_moi) and not st.session_state.bn_list:
        st.warning(":material/warning: Vui lòng thêm ít nhất 1 bệnh nhân trước khi xếp lịch.")
    elif bam_xep:
        tien_hanh_xep(lam_moi=False)
        st.rerun()
    elif bam_moi:
        if st.session_state.get('df_schedule') is None or st.session_state.df_schedule.empty:
            with st.spinner("Đang tính lịch gọn nhất..."): tien_hanh_xep(lam_moi=True)
            st.rerun()
        st.session_state.hoi_xep_moi = date_str
    if st.session_state.get('hoi_xep_moi') == date_str:
        _df_cu = st.session_state.get('df_schedule')
        _tay = 0 if _df_cu is None or 'Chinh_Tay' not in _df_cu.columns else int(((_df_cu['Chinh_Tay'].fillna("") != "") & (_df_cu['Loai_Thoi_Gian'] == "Thực hiện")).sum())
        st.warning("Xếp lại lịch mới sẽ **bỏ toàn bộ giờ đang có**" + (f", kể cả {_tay} lượt đã chỉnh tay" if _tay else "") + ". Bạn có muốn tiếp tục?")
        col_h1, col_h2 = st.columns(2)
        if col_h1.button(":material/autorenew: Đồng ý xếp lại từ đầu", type="primary", use_container_width=True):
            st.session_state.pop('hoi_xep_moi')
            with st.spinner("Đang tính lịch gọn nhất..."): tien_hanh_xep(lam_moi=True)
            st.rerun()
        if col_h2.button("Giữ lịch hiện tại", use_container_width=True):
            st.session_state.pop('hoi_xep_moi')
            st.rerun()

    if st.session_state.get('ket_qua_xep'):
        st.success(f":material/check_circle: {st.session_state.ket_qua_xep}")
    if st.session_state.get('lich_truoc') is not None and st.button(":material/undo: Khôi phục lịch trước khi xếp lại"):
        _bc = tao_boi_canh()
        luu_lich(lich_sang_luot(st.session_state.lich_truoc, _bc), _bc)
        st.session_state.lich_truoc, st.session_state.unscheduled_logs = None, []
        st.session_state.ket_qua_xep = "Đã khôi phục lịch trước khi xếp lại."
        ghi_nhat_ky("Khôi phục lịch trước", "", date_str)
        st.rerun()

    df_schedule_ready = False
    if st.session_state.get('df_schedule') is not None:
        df_schedule = st.session_state.df_schedule
        bc_ht = tao_boi_canh()
        luot_ht = lich_sang_luot(df_schedule, bc_ht)
        if os.path.exists(file_ngay('sched', date_str)):
            _lan = next((d for d in doc_nhat_ky(ttl=600) if d.get('Ngay_Lich') == date_str and d.get('Hanh_Dong') in HANH_DONG_LICH), None)
            st.caption(f":material/calendar_month: Lịch ngày **{selected_date.strftime('%d/%m/%Y')}**" + (f" · cập nhật gần nhất lúc {_lan['Thoi_Gian'][11:16]} ngày {_lan['Thoi_Gian'][8:10]}/{_lan['Thoi_Gian'][5:7]} bởi **{_lan['Nguoi_Dung']}**" if _lan else ""))
        else:
            st.info(":material/calendar_month: Lịch bên dưới được chép từ ngày làm việc trước. Bấm **Tiến hành xếp lịch** để áp dụng cho ngày này.")

        # Danh sách BN đã thay đổi nhưng lịch chưa cập nhật theo
        _can = {(ma, v) for ma, b in bc_ht.bn.items() for v in ([xl.KHAM] if b['kham'] else []) + [t for t in b['y_lenh'] if t in bc_ht.dm]}
        _co = {l.khoa for l in luot_ht}
        _thieu, _du = _can - _co - st.session_state.get('loi_khoa', set()), _co - _can
        if _thieu or _du:
            _tin = ([f"{len(_thieu)} lượt của {len({m for m, _ in _thieu})} BN chưa có trong lịch"] if _thieu else []) + ([f"{len(_du)} lượt không còn trong y lệnh"] if _du else [])
            st.info(f":material/notifications: Danh sách bệnh nhân đã thay đổi: {', '.join(_tin)}. Bấm **Tiến hành xếp lịch** để cập nhật, giờ của các BN khác được giữ nguyên.")

        xung_dot = xl.kiem_tra(bc_ht, luot_ht)
        if xung_dot:
            st.error(f":material/warning: Lịch đang có {len(xung_dot)} xung đột")
            for x in xung_dot[:8]: st.markdown(f"- {chu_md(x)}")
            if len(xung_dot) > 8: st.caption(f"... và {len(xung_dot) - 8} xung đột khác.")
            if st.button(":material/lightbulb: Gợi ý cách xử lý các xung đột này"):
                st.session_state.nhap_chinh = {'rev': st.session_state.sched_rev, 'khoa': None}
                st.rerun()
        _luu_y = [f"**{l.ten_bn}** – {l.viec} lúc {xl.gio(l.bd)}: {c}" for l in sorted(luot_ht, key=lambda l: l.bd) if l.khoa in _can for c in xl.canh_bao_rieng(bc_ht, l)]
        if _luu_y:
            with st.expander(f":material/alarm: {len(_luu_y)} lượt cần xem lại (ngoài giờ làm việc, sau giờ ra viện...)"):
                for x in _luu_y: st.markdown(f"- {chu_md(x)}")

        if st.session_state.get('unscheduled_logs'):
            st.error(":material/warning: CẢNH BÁO KHÔNG XẾP ĐƯỢC LỊCH (VƯỢT KHUNG GIỜ LÀM VIỆC / THIẾU MÁY)")
            for log in st.session_state.unscheduled_logs:
                st.markdown(f"- {chu_md(log)}")

        if df_schedule.empty:
            st.warning("Chưa có thủ thuật nào được xếp lịch trong khung giờ hiện tại.")
        else:
            df_schedule_ready = True
            df_schedule['Start_str'] = df_schedule['Start'].dt.strftime('%H:%M')
            df_schedule['Finish_str'] = df_schedule['Finish'].dt.strftime('%H:%M')

            for _c in ('Thay_Doi', 'Gio_Cu', 'Tang_Ca', 'Uu_Tien', 'Chinh_Tay'):
                if _c not in df_schedule.columns: df_schedule[_c] = ""
                df_schedule[_c] = df_schedule[_c].fillna("").astype(str).replace("nan", "")
                if _c in ('Tang_Ca', 'Uu_Tien'): df_schedule[_c] = df_schedule[_c].str.replace(r'^\W+', '', regex=True)      # lịch lưu trước 23/12/2026 có icon ở đầu

            def _change_note(r):
                parts = []
                if r.get('Uu_Tien'): parts.append(r['Uu_Tien'])
                if r.get('Tang_Ca'): parts.append(r['Tang_Ca'])
                gc = f" (cũ: {r['Gio_Cu']})" if r['Gio_Cu'] else ""
                if r['Chinh_Tay']: parts.append(f"{r['Chinh_Tay']} chỉnh{gc}")
                elif r['Thay_Doi'] == "Mới": parts.append("Mới")
                elif r['Thay_Doi'] in ("Đổi giờ", "Đổi NV"): parts.append(f"{r['Thay_Doi']}{gc}")
                return " · ".join(parts)
            df_schedule['Ghi_Chu_TD'] = df_schedule.apply(_change_note, axis=1)

            def style_schedule_table(df):
                def hl_row(row):
                    note = str(row.get('Ghi chú', '')).split(" · ")
                    if any(p.startswith(("Đổi giờ", "Đổi NV")) for p in note):
                        return ['background-color: #FFFBEB; color: #B45309; font-weight: 600;'] * len(row)
                    if "Tăng ca" in note:
                        return ['background-color: #FFF1F2; color: #BE123C; font-weight: 600;'] * len(row)
                    if "Ưu tiên" in note:
                        return ['background-color: #EFF6FF; color: #1D4ED8; font-weight: 600;'] * len(row)
                    if any(" chỉnh" in p for p in note):
                        return ['background-color: #F5F3FF; color: #6D28D9; font-weight: 600;'] * len(row)
                    if "Mới" in note:
                        return ['background-color: #ECFDF5; color: #047857; font-weight: 600;'] * len(row)
                    return [''] * len(row)
                return df.style.apply(hl_row, axis=1)

            _changed = df_schedule[(df_schedule['Ghi_Chu_TD'] != "") & (df_schedule['Loai_Thoi_Gian'] == "Thực hiện")].sort_values(by='Start')
            if not _changed.empty:
                n_moi = sum(1 for _, r in _changed.iterrows() if r['Thay_Doi'] == "Mới")
                n_doi = sum(1 for _, r in _changed.iterrows() if r['Thay_Doi'] in ("Đổi giờ", "Đổi NV"))
                n_tay = int((_changed['Chinh_Tay'] != "").sum())
                n_ut = sum(1 for _, r in _changed.iterrows() if r.get('Uu_Tien'))
                n_tc = sum(1 for _, r in _changed.iterrows() if r.get('Tang_Ca'))
                with st.expander(f":material/notifications: Chi tiết {len(_changed)} mục ghi chú lịch trình ({n_ut} ưu tiên · {n_tc} tăng ca · {n_moi} mới · {n_doi} đổi giờ/NV · {n_tay} chỉnh tay)", expanded=True):
                    st.caption(":material/info: Thủ thuật ưu tiên được xếp trước trong giờ hành chính; thủ thuật ngoài giờ hành chính được phân cho nhân viên tăng ca; giờ của BN cũ được giữ nguyên nếu còn nằm trong khung giờ làm việc và tuân thủ quy tắc hiện hành:")
                    df_ch_view = _changed[['Ten_BN', 'Task', 'Ten_NV_Full', 'Start_str', 'Finish_str', 'Ghi_Chu_TD']].rename(
                        columns={'Ten_BN': 'Bệnh nhân', 'Task': 'Thủ thuật', 'Ten_NV_Full': 'Nhân viên', 'Start_str': 'Bắt đầu', 'Finish_str': 'Kết thúc', 'Ghi_Chu_TD': 'Ghi chú'}
                    ).reset_index(drop=True)
                    df_ch_view.insert(0, 'STT', range(1, len(df_ch_view) + 1))
                    st.dataframe(style_schedule_table(df_ch_view), hide_index=True, use_container_width=True)

            df_export = df_schedule.copy()
            df_export['Ngày'] = df_export['Start'].dt.strftime('%d/%m/%Y')
            df_export['Ghi chú thay đổi'] = df_export['Ghi_Chu_TD']
            df_export = df_export[['Ngày', 'Ten_NV_Full', 'Ma_BN', 'Ten_BN', 'Task', 'Start_str', 'Finish_str', 'Ghi chú thay đổi']]
            df_export.columns = ['Ngày', 'Nhân Viên', 'Mã BN', 'Tên Bệnh Nhân', 'Thủ thuật', 'Bắt Đầu', 'Kết Thúc', 'Ghi chú thay đổi']
            for _ecol in ['Nhân Viên', 'Mã BN', 'Tên Bệnh Nhân', 'Thủ thuật', 'Ghi chú thay đổi']:
                df_export[_ecol] = df_export[_ecol].apply(safe_excel_cell)
            df_export.sort_values(by=['Nhân Viên', 'Bắt Đầu'], inplace=True)
            df_export = df_export.reset_index(drop=True)
            df_export.insert(0, 'STT', range(1, len(df_export) + 1))

            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df_export.to_excel(writer, index=False, sheet_name='Lich_Trinh')
                build_bn_export_df(st.session_state.bn_list).to_excel(writer, index=False, sheet_name='Danh_Sach_BN')
            st.download_button(":material/download: TẢI XUỐNG FILE EXCEL LỊCH PHÂN CÔNG", data=buffer.getvalue(), file_name=f"Lich_YHCT_{selected_date.strftime('%d%m%Y')}.xlsx", type="primary")

# ==========================================
# CHỈNH GIỜ TỪNG THỦ THUẬT
# ==========================================
def mo_ta_doi(cu, moi):
    s = f"{cu.ten_bn} – {cu.viec}: {xl.gio(cu.bd)} → {xl.gio(moi.bd)}"
    return s if cu.nv == moi.nv else f"{s}, {ten_nv_dict.get(cu.nv, cu.nv)} → {ten_nv_dict.get(moi.nv, moi.nv)}"

def luu_chinh_gio(bc, goc, thay, ghim, cach):
    """Áp dụng các lượt trong `thay` (khóa -> lượt mới), lưu lịch và ghi nhật ký."""
    luot = [thay.get(l.khoa, l) for l in goc]
    doi = [l for l in goc if l.khoa in thay and (l.bd, l.nv) != (thay[l.khoa].bd, thay[l.khoa].nv)]
    doi.sort(key=lambda l: not ghim or l.khoa != ghim.khoa)      # lượt người dùng chỉnh đứng đầu
    dong = [mo_ta_doi(l, thay[l.khoa]) for l in doi]
    kham_doi = {}
    for l in thay.values():
        if l.viec == xl.KHAM and bc.bn.get(l.ma_bn, {}).get('gio_kham') is not None:
            kham_doi[l.ma_bn] = l.hen = xl.gio(l.bd)      # giờ hẹn khám đi theo giờ vừa chỉnh
    if kham_doi:
        for b in st.session_state.bn_list:
            if str(b['Ma_BN']) in kham_doi: b['Gio_Kham'] = kham_doi[str(b['Ma_BN'])]
        save_bn_data_db(st.session_state.bn_list, date_str)
    luu_lich(luot, bc)
    con = len(xl.kiem_tra(bc, luot))
    st.session_state.ket_qua_xep = f"Đã lưu {len(dong)} thay đổi" + (f", còn {con} xung đột cần xử lý." if con else ", lịch không có xung đột.")
    ghi_nhat_ky("Chỉnh giờ" if ghim else "Xử lý xung đột", (f"[{cach}] " if cach else "") + (" ⇒ kéo theo: " if ghim else "; ").join([dong[0], "; ".join(dong[1:])] if dong[1:] else dong), date_str)

if df_schedule_ready:
    with st.container(border=True, key="sec_block_edit"):
        section_header(":edit", "CHỈNH GIỜ THỦ THUẬT", ten_nguoi_dung(), "#DB2777", accent="pink")
        _nhan_nv = {c: f"{ten_nv_dict.get(c, c)} ({c})" for c in bs_list + ktv_list}
        _ma_nv = {v: k for k, v in _nhan_nv.items()}
        nhap = st.session_state.get('nhap_chinh')
        if nhap and nhap['rev'] != st.session_state.sched_rev: nhap = None
        theo_khoa = {l.khoa: l for l in luot_ht}

        if not nhap:
            col_g1, col_g2 = st.columns(2)
            _ds_bn = sorted({l.ma_bn: l.ten_bn for l in luot_ht}.items(), key=lambda x: norm_key(x[1]))
            _ten_bn = dict(_ds_bn)
            g_bn = col_g1.selectbox(":material/bed: Bệnh nhân", options=[m for m, _ in _ds_bn], format_func=lambda m: f"{_ten_bn.get(m, m)} ({m})", key="cg_bn")
            _ds_l = sorted((l for l in luot_ht if l.ma_bn == g_bn), key=lambda l: l.bd)
            g_viec = col_g2.selectbox(":material/syringe: Lượt cần chỉnh", options=[l.viec for l in _ds_l], key=f"cg_viec_{g_bn}",
                                      format_func=lambda v: next((f"{xl.gio(l.bd)}–{xl.gio(l.kt)} · {v} · {ten_nv_dict.get(l.nv, l.nv)}" for l in _ds_l if l.viec == v), v))
            l_cu = theo_khoa[(g_bn, g_viec)]
            _la_bs = l_cu.viec == xl.KHAM or tt_role.get(l_cu.viec) == 'BS'
            _nvs = bs_list if _la_bs else ktv_list
            _kk = f"{st.session_state.sched_rev}_{g_bn}_{g_viec}"
            col_g3, col_g4, col_g5 = st.columns([1, 2, 1.2], vertical_alignment="bottom")
            g_gio = col_g3.text_input(":material/schedule: Giờ bắt đầu mới", value=xl.gio(l_cu.bd), key=f"cg_gio_{_kk}")
            g_nv = col_g4.selectbox(":material/badge: Nhân viên thực hiện", options=_nvs, format_func=lambda c: _nhan_nv[c], index=_nvs.index(l_cu.nv) if l_cu.nv in _nvs else 0, key=f"cg_nv_{_kk}")
            if col_g5.button(":material/save: Lưu giờ mới", type="primary", use_container_width=True):
                _g = parse_time_input(g_gio)
                if vua_dong_bo: st.warning("Lịch vừa được một phiên khác cập nhật. Vui lòng kiểm tra lại rồi bấm lần nữa.")
                elif not _g: st.error("Giờ chưa hợp lệ. Vui lòng nhập dạng HH:MM, ví dụ 08:30.")
                elif xl.phut(_g) + l_cu.tt + l_cu.cho > xl.CUOI_NGAY: st.error("Lượt này sẽ kéo dài qua nửa đêm.")
                elif (xl.phut(_g), g_nv) == (l_cu.bd, l_cu.nv): st.info("Giờ và nhân viên chưa thay đổi.")
                else:
                    ghim = replace(l_cu, bd=xl.phut(_g), nv=g_nv, chinh_tay=ten_nguoi_dung(), thay_doi="Chỉnh tay",
                                   gio_cu=xl.gio(l_cu.bd) if xl.phut(_g) != l_cu.bd else ten_nv_dict.get(l_cu.nv, l_cu.nv))
                    if xl.de_xuat(bc_ht, luot_ht, ghim) or xl.canh_bao_rieng(bc_ht, ghim):
                        st.session_state.nhap_chinh = {'rev': st.session_state.sched_rev, 'khoa': ghim.khoa, 'ghim': ghim}
                    else: luu_chinh_gio(bc_ht, luot_ht, {ghim.khoa: ghim}, ghim, "")
                    st.rerun()
            st.caption("App kiểm tra ngay trùng giờ của BN, của nhân viên, số máy và thứ tự khám → thủ thuật → xếp cuối. Giờ đã chỉnh tay được giữ nguyên khi bấm **Tiến hành xếp lịch**.")
        else:
            ghim = nhap.get('ghim')
            thay_ghim = {ghim.khoa: ghim} if ghim else {}
            if ghim: st.markdown(f"**Đang chỉnh:** {chu_md(mo_ta_doi(theo_khoa[ghim.khoa], ghim))}")
            for c in (xl.canh_bao_rieng(bc_ht, ghim) if ghim else []): st.warning(f":material/warning: Giờ mới {chu_md(c)}.")
            goi_y = xl.de_xuat(bc_ht, luot_ht, ghim)
            if goi_y:
                bang, thay_bang, loi_bang = [], dict(thay_ghim), []
                _nv_hien = lambda c: _nhan_nv.get(c, ten_nv_dict.get(c, c))
                for g in goi_y:
                    m = g.moi or g.cu
                    bang.append({'Bệnh nhân': g.cu.ten_bn, 'Lượt': g.cu.viec, 'Giờ cũ': xl.gio(g.cu.bd), 'Giờ mới': xl.gio(m.bd), 'Nhân viên mới': _nv_hien(m.nv),
                                 'Vì sao bị ảnh hưởng': ("" if g.moi else "Chưa tìm được giờ trống. ") + g.ly_do, 'Nhân viên cũ': ten_nv_dict.get(g.cu.nv, g.cu.nv)})
                st.markdown(f"**{len(goi_y)} lượt khác bị ảnh hưởng.** App đã điền sẵn giờ gần giờ cũ nhất còn trống; bạn có thể sửa cột *Giờ mới* và *Nhân viên mới*:")
                sua = st.data_editor(pd.DataFrame(bang), hide_index=True, use_container_width=True, num_rows="fixed",
                                     key=f"cg_bang_{nhap['rev']}_{nhap['khoa']}_{ghim.bd if ghim else ''}",
                                     disabled=['Bệnh nhân', 'Lượt', 'Giờ cũ', 'Vì sao bị ảnh hưởng', 'Nhân viên cũ'],
                                     column_config={'Nhân viên mới': st.column_config.SelectboxColumn("Nhân viên mới (sửa được)", options=list(_ma_nv), required=True),
                                                    'Giờ mới': st.column_config.TextColumn("Giờ mới (sửa được)", required=True)})
                if any(not g.moi for g in goi_y):
                    st.caption("Dòng ghi *Chưa tìm được giờ trống* là lượt không còn chỗ trống phù hợp với giờ bạn vừa chọn. Hãy bấm **Hủy** rồi chọn giờ khác, hoặc tự nhập giờ cho lượt đó.")
                da_sua = False
                for g, (_, d) in zip(goi_y, sua.iterrows()):
                    _g, nv = parse_time_input(d['Giờ mới']), _ma_nv.get(d['Nhân viên mới'], g.cu.nv)
                    m = g.moi or g.cu
                    if not _g or xl.phut(_g) + g.cu.tt + g.cu.cho > xl.CUOI_NGAY:
                        loi_bang.append(f"{g.cu.ten_bn} – {g.cu.viec}: giờ '{d['Giờ mới']}' chưa hợp lệ.")
                        continue
                    if nv in _nhan_nv and nv not in (bs_list if g.cu.viec == xl.KHAM or tt_role.get(g.cu.viec) == 'BS' else ktv_list):
                        loi_bang.append(f"{g.cu.ten_bn} – {g.cu.viec}: {ten_nv_dict.get(nv, nv)} không thuộc nhóm phụ trách thủ thuật này.")
                        continue
                    if (xl.phut(_g), nv) == (m.bd, m.nv): thay_bang[g.cu.khoa] = m
                    else:
                        da_sua = True
                        thay_bang[g.cu.khoa] = replace(g.cu, bd=xl.phut(_g), nv=nv, chinh_tay=ten_nguoi_dung(), thay_doi="Chỉnh tay", gio_cu=xl.gio(g.cu.bd))
                for x in loi_bang: st.error(chu_md(x))
                con_lai = [] if loi_bang else xl.kiem_tra(bc_ht, [thay_bang.get(l.khoa, l) for l in luot_ht])
                if con_lai:
                    st.warning(f"Theo giờ trong bảng, lịch vẫn còn {len(con_lai)} xung đột:")
                    for x in con_lai[:6]: st.markdown(f"- {chu_md(x)}")
                elif not loi_bang: st.success(":material/check_circle: Theo giờ trong bảng, lịch không còn xung đột.")

                col_l1, col_l2, col_l3, col_l4 = st.columns([1.4, 1.4, 1.3, 0.8])
                tu_dong = {**thay_ghim, **{g.cu.khoa: g.moi for g in goi_y if g.moi}}
                if col_l1.button(":material/check_circle: Đồng ý chỉnh tự động", type="primary", use_container_width=True, disabled=len(tu_dong) == len(thay_ghim), help="Áp dụng đúng các giờ app gợi ý ban đầu"):
                    luu_chinh_gio(bc_ht, luot_ht, tu_dong, ghim, "tự động theo gợi ý")
                    st.rerun()
                if col_l2.button(":material/edit: Lưu theo giờ tôi đã sửa", use_container_width=True, disabled=not da_sua or bool(loi_bang), help="Sửa bảng ở trên trước khi bấm"):
                    luu_chinh_gio(bc_ht, luot_ht, thay_bang, ghim, "chỉnh thủ công")
                    st.rerun()
                if ghim and col_l3.button(":material/push_pin: Chỉ lưu lượt này", use_container_width=True, help="Các lượt bị ảnh hưởng giữ giờ cũ và được báo xung đột để chỉnh sau"):
                    luu_chinh_gio(bc_ht, luot_ht, thay_ghim, ghim, "chưa xử lý lượt bị ảnh hưởng")
                    st.rerun()
            else:
                if not ghim: st.success("Lịch không còn xung đột.")
                col_l1, _, _, col_l4 = st.columns([1.4, 1.4, 1.3, 0.8])
                if ghim and col_l1.button(":material/save: Vẫn lưu giờ này", type="primary", use_container_width=True):
                    luu_chinh_gio(bc_ht, luot_ht, thay_ghim, ghim, "")
                    st.rerun()
            if col_l4.button("Hủy", use_container_width=True, key="cg_huy"):
                st.session_state.pop('nhap_chinh', None)
                st.rerun()

# ==========================================
# KHU VỰC 4: TRA CỨU LỊCH TRÌNH CÁ NHÂN & BIỂU ĐỒ GANTT
# ==========================================
if df_schedule_ready:
    with st.container(border=True, key="sec_block_04"):
        section_header("04", "TRA CỨU LỊCH TRÌNH CÁ NHÂN & BIỂU ĐỒ GANTT", f"{len(df_schedule[df_schedule['Loai_Thoi_Gian']=='Thực hiện'])} lượt thực hiện", "#7C3AED", accent="purple")

        col_tc_nv, col_tc_bn = st.columns(2)
        with col_tc_nv:
            with st.container(border=True):
                _ma_goc = df_schedule['Nhan_Vien'].str.replace(" (Theo dõi)", "", regex=False)
                _ten_ma = dict(zip(_ma_goc, df_schedule['Ten_NV_Full'].str.replace(" (Theo dõi)", "", regex=False)))
                nv_chon = st.selectbox(":material/badge: Tra cứu lịch Nhân viên:", options=[""] + list(_ten_ma), format_func=lambda m: f"{_ten_ma[m]} ({m})" if m else "-- Chọn Nhân viên --")
                if nv_chon:
                    df_nv = df_schedule[_ma_goc == nv_chon].sort_values(by='Start')
                    df_nv_view = df_nv[['Start_str', 'Finish_str', 'Task', 'Ten_BN', 'Ghi_Chu_TD']].rename(
                        columns={'Start_str': 'Bắt đầu', 'Finish_str': 'Kết thúc', 'Task': 'Công việc', 'Ten_BN': 'Bệnh nhân', 'Ghi_Chu_TD': 'Ghi chú'}
                    ).reset_index(drop=True)
                    df_nv_view.insert(0, 'STT', range(1, len(df_nv_view) + 1))
                    st.dataframe(style_schedule_table(df_nv_view), hide_index=True, use_container_width=True)

        with col_tc_bn:
            with st.container(border=True):
                _ten_bn_ma = dict(zip(df_schedule['Ma_BN'].astype(str), df_schedule['Ten_BN'].astype(str)))
                bn_chon = st.selectbox(":material/bed: Tra cứu lịch Bệnh nhân:", options=[""] + list(_ten_bn_ma), format_func=lambda m: f"{_ten_bn_ma[m]} ({m})" if m else "-- Chọn Bệnh nhân --")
                if bn_chon:
                    df_bn = df_schedule[df_schedule['Ma_BN'].astype(str) == bn_chon].sort_values(by='Start')
                    df_bn_view = df_bn[['Start_str', 'Finish_str', 'Task', 'Ten_NV_Full', 'Ghi_Chu_TD']].rename(
                        columns={'Start_str': 'Bắt đầu', 'Finish_str': 'Kết thúc', 'Task': 'Thủ thuật', 'Ten_NV_Full': 'Nhân viên phụ trách', 'Ghi_Chu_TD': 'Ghi chú'}
                    ).reset_index(drop=True)
                    df_bn_view.insert(0, 'STT', range(1, len(df_bn_view) + 1))
                    st.dataframe(style_schedule_table(df_bn_view), hide_index=True, use_container_width=True)

        with st.expander(":material/bar_chart: HIỂN THỊ / THU GỌN BIỂU ĐỒ GANTT", expanded=False):
            def sort_nv_group(name): return (name.replace(" (Theo dõi)", ""), 1 if " (Theo dõi)" in name else 0)
            y_order = sorted(df_schedule['Nhan_Vien'].unique(), key=sort_nv_group)

            st.subheader("Lịch trình Tổng quát Nhân viên")
            fig_nv = px.timeline(
                df_schedule, x_start="Start", x_end="Finish", y="Nhan_Vien", color="Base_Task", text="Ma_BN",
                custom_data=['Task', 'Start_str', 'Finish_str', 'Ten_BN', 'Ten_NV_Full', 'Ghi_Chu_TD'],
                color_discrete_sequence=px.colors.qualitative.Safe + px.colors.qualitative.Pastel
            )
            fig_nv.update_traces(
                marker_line_color='rgba(15,23,42,0.28)', marker_line_width=1, opacity=0.92,
                textfont=dict(color='#0F172A', size=12, weight="bold"),
                hovertemplate="<b>%{customdata[4]}</b><br>Bệnh nhân: %{customdata[3]}<br>Thủ thuật: %{customdata[0]}<br>Thời gian: %{customdata[1]} - %{customdata[2]}<br>%{customdata[5]}<extra></extra>",
                textposition='inside', insidetextanchor='middle'
            )
            fig_nv.update_layout(
                font=dict(family="Be Vietnam Pro, sans-serif", color="#0F172A"),
                yaxis=dict(categoryorder='array', categoryarray=y_order, autorange="reversed", title="", gridcolor="#E2E8F0"),
                xaxis=dict(tickformat="%H:%M", title="", gridcolor="#E2E8F0"),
                legend_title="Chú thích Y lệnh", uniformtext_minsize=10, uniformtext_mode='hide',
                plot_bgcolor="#F8FAFC", paper_bgcolor="#FFFFFF", height=700,
                margin=dict(l=10, r=10, t=20, b=10)
            )
            st.plotly_chart(fig_nv, use_container_width=True)

            st.subheader("Lộ trình Bệnh nhân di chuyển")
            fig_bn = px.timeline(
                df_schedule, x_start="Start", x_end="Finish", y="Ma_BN", color="Base_Task", text="Task",
                custom_data=['Ten_NV_Full', 'Start_str', 'Finish_str', 'Task', 'Ten_BN', 'Ghi_Chu_TD'],
                color_discrete_sequence=px.colors.qualitative.Safe + px.colors.qualitative.Pastel
            )
            fig_bn.update_traces(
                marker_line_color='rgba(15,23,42,0.28)', marker_line_width=1, opacity=0.92,
                textfont=dict(color='#0F172A', size=12, weight="bold"),
                hovertemplate="<b>Bệnh nhân: %{customdata[4]}</b><br>Nhân viên: %{customdata[0]}<br>Thủ thuật: %{customdata[3]}<br>Thời gian: %{customdata[1]} - %{customdata[2]}<br>%{customdata[5]}<extra></extra>",
                textposition='inside', insidetextanchor='middle'
            )
            fig_bn.update_layout(
                font=dict(family="Be Vietnam Pro, sans-serif", color="#0F172A"),
                yaxis=dict(autorange="reversed", title="", gridcolor="#E2E8F0"),
                xaxis=dict(tickformat="%H:%M", title="", gridcolor="#E2E8F0"),
                showlegend=False, uniformtext_minsize=10, uniformtext_mode='hide',
                plot_bgcolor="#F8FAFC", paper_bgcolor="#FFFFFF", height=500,
                margin=dict(l=10, r=10, t=20, b=10)
            )
            st.plotly_chart(fig_bn, use_container_width=True)

# ==========================================
# KHU VỰC 5 (MỤC CUỐI): ĐIỀU CHỈNH SỐ LƯỢNG MÁY MÓC THỰC TẾ (MENU THẢ XUỐNG)
# ==========================================
total_may = int(st.session_state.may_data['So_Luong'].sum())
total_def = int(st.session_state.may_data['So_Luong_Mac_Dinh'].sum())
with st.container(border=True, key="sec_block_05"):
    section_header("05", "ĐIỀU CHỈNH SỐ LƯỢNG MÁY MÓC THỰC TẾ", f"{total_may} / {total_def} máy hoạt động", "#0D9488", accent="teal")

    diff_msgs, zero_msgs = [], []
    for _, r_m in st.session_state.may_data.iterrows():
        sl_now, sl_def = int(r_m['So_Luong']), int(r_m['So_Luong_Mac_Dinh'])
        if sl_now == 0:
            zero_msgs.append(f"**{r_m['Ten_May']}** ({r_m['Thu_Thuat']})")
        elif sl_now != sl_def:
            diff_msgs.append(f"**{r_m['Ten_May']}**: {sl_now} máy *(mặc định {sl_def})*")

    if diff_msgs:
        st.info(":material/push_pin: **Đã điều chỉnh số lượng máy thực tế:** " + " · ".join(diff_msgs))
    if zero_msgs:
        st.warning(":material/warning: **Máy đang ngưng hoạt động (SL = 0):** " + ", ".join(zero_msgs) + " — Các thủ thuật dùng máy này sẽ không thể xếp lịch.")

    with st.expander(f":material/tune: Bấm để mở / thu gọn bảng điều chỉnh số lượng máy ({total_may} / {total_def} máy đang hoạt động)", expanded=False):
        col_m_info, col_m_reset = st.columns([3.5, 1.2])
        with col_m_info:
            if st.session_state.is_admin:
                st.caption(f":material/shield_person: **Đang ở chế độ Admin:** Mọi thay đổi số lượng máy tại đây sẽ tự động lưu thành **mặc định mới** (không bị reset lại). Tổng mặc định hiện tại: **{total_def}** máy.")
            else:
                st.caption(f":material/settings: Nhập số lượng máy thực tế hoạt động trong ngày (mặc định tổng **{total_def}** máy). Thuật toán sẽ xếp lịch dựa trên số lượng máy bạn nhập (nhập **0** nếu máy đang bảo trì/hỏng).")
        with col_m_reset:
            if st.button(":material/restart_alt: Khôi phục mặc định", use_container_width=True, key="btn_reset_may"):
                st.session_state.may_data = get_default_may()
                st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                save_may_data_db(st.session_state.may_data, date_str)
                st.rerun()

        tab_m_quick, tab_m_detail = st.tabs([":material/dialpad: Điều chỉnh nhanh theo ô số", ":material/table_view: Bảng chi tiết & Ghi chú tình trạng máy"])
        with tab_m_quick:
            may_df_cur = st.session_state.may_data
            new_sl_values = []
            rows_m = list(may_df_cur.iterrows())
            for row_start in range(0, len(rows_m), 4):
                m_cols = st.columns(4, gap="medium")
                for col_i, (idx_m, r_m) in enumerate(rows_m[row_start:row_start + 4]):
                    with m_cols[col_i]:
                        with st.container(border=True):
                            cur_sl = int(r_m['So_Luong'])
                            def_sl = int(r_m['So_Luong_Mac_Dinh'])
                            val_m = st.number_input(
                                f":material/monitor_heart: {r_m['Ten_May']} (MĐ: {def_sl})",
                                min_value=0, max_value=100, value=cur_sl, step=1,
                                help=f"Thủ thuật: {r_m['Thu_Thuat']} · Phụ trách: {r_m['Phu_Trach']} · {r_m['Thoi_Gian']} · Mặc định: {def_sl} máy",
                                key=f"may_num_{idx_m}_{st.session_state.get('may_ver', 0)}"
                            )
                            tt_esc = html_escape(str(r_m['Thu_Thuat']), quote=True)
                            st.markdown(
                                f"<div style='font-size:0.82rem; color:#64748B; font-style:italic; min-height:2.6em; line-height:1.3; margin-top:-6px;'>{tt_esc}</div>",
                                unsafe_allow_html=True
                            )
                            new_sl_values.append(int(val_m))

            if new_sl_values != may_df_cur['So_Luong'].astype(int).tolist():
                st.session_state.may_data['So_Luong'] = new_sl_values
                if st.session_state.is_admin:
                    new_mach = dict(admin_cfg.get("machine_defaults") or DEFAULT_MACHINE_CAPS)
                    for idx_u, r_u in st.session_state.may_data.iterrows():
                        new_mach[clean_str(r_u['Ten_May'])] = int(r_u['So_Luong'])
                    new_cfg = dict(admin_cfg)
                    new_cfg["machine_defaults"] = new_mach
                    save_admin_config(new_cfg, sync_excel=False)
                    st.session_state.admin_cfg = new_cfg
                    st.session_state.admin_ver = st.session_state.get('admin_ver', 0) + 1
                    st.session_state.may_data = normalize_may(st.session_state.may_data, cfg=new_cfg)
                    st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                save_may_data_db(st.session_state.may_data, date_str)
                st.rerun()

        with tab_m_detail:
            may_display = st.session_state.may_data.copy()
            may_display.insert(0, 'STT', range(1, len(may_display) + 1))
            edited_may = st.data_editor(
                may_display,
                key=f"may_editor_widget_{st.session_state.get('may_ed_ver', 0)}",
                column_config={
                    "STT": st.column_config.NumberColumn("STT", disabled=True, width="small"),
                    "Ten_May": st.column_config.TextColumn("Tên máy móc", disabled=True),
                    "Thu_Thuat": st.column_config.TextColumn("Thủ thuật áp dụng", disabled=True),
                    "Phu_Trach": st.column_config.TextColumn("Phụ trách", disabled=True),
                    "Thoi_Gian": st.column_config.TextColumn("Thời gian thực hiện", disabled=True),
                    "So_Luong_Mac_Dinh": st.column_config.NumberColumn("SL mặc định", disabled=True),
                    "So_Luong": st.column_config.NumberColumn("SL thực tế (Điều chỉnh)", min_value=0, max_value=100, step=1, required=True),
                    "Ghi_Chu": st.column_config.TextColumn("Ghi chú (Vd: Bảo trì 1 máy)")
                },
                hide_index=True, use_container_width=True
            )
            edited_may_clean = normalize_may(edited_may.drop(columns=['STT']))
            if not edited_may_clean.equals(st.session_state.may_data):
                if st.session_state.is_admin:
                    new_mach = dict(admin_cfg.get("machine_defaults") or DEFAULT_MACHINE_CAPS)
                    for _, r_u in edited_may_clean.iterrows():
                        new_mach[clean_str(r_u['Ten_May'])] = int(r_u['So_Luong'])
                    new_cfg = dict(admin_cfg)
                    new_cfg["machine_defaults"] = new_mach
                    save_admin_config(new_cfg, sync_excel=False)
                    st.session_state.admin_cfg = new_cfg
                    st.session_state.admin_ver = st.session_state.get('admin_ver', 0) + 1
                    edited_may_clean = normalize_may(edited_may_clean, cfg=new_cfg)
                st.session_state.may_data = edited_may_clean
                st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                save_may_data_db(st.session_state.may_data, date_str)
                st.rerun()

# ==========================================
# KHU VỰC 6: NHẬT KÝ
# ==========================================
with st.container(border=True, key="sec_block_06"):
    section_header("06", "NHẬT KÝ XẾP LỊCH", f"Lưu {DATA_RETENTION_DAYS} ngày", "#475569", accent="slate")
    if st.toggle(":material/history: Hiện nhật ký", key="hien_nhat_ky"):
        nk = doc_nhat_ky()
        col_nk1, col_nk2 = st.columns(2)
        nk_ngay = col_nk1.radio("Phạm vi", [f"Lịch ngày {selected_date.strftime('%d/%m/%Y')}", "Tất cả"], horizontal=True, key="nk_ngay")
        nk_ai = col_nk2.selectbox("Người thực hiện", ["Tất cả"] + sorted({d['Nguoi_Dung'] for d in nk}), key="nk_ai")
        nk = [d for d in nk if (nk_ngay == "Tất cả" or d.get('Ngay_Lich') == date_str) and nk_ai in ("Tất cả", d['Nguoi_Dung'])]
        if nk:
            _ngay_vn = lambda s: f"{s[8:10]}/{s[5:7]}/{s[:4]}" if s else ""
            st.dataframe(pd.DataFrame([{
                'Thời gian': f"{_ngay_vn(d['Thoi_Gian'])} {d['Thoi_Gian'][11:]}", 'Người thực hiện': d['Nguoi_Dung'], 'Tài khoản': d.get('Tai_Khoan', ''),
                'Hành động': d['Hanh_Dong'], 'Lịch ngày': _ngay_vn(d.get('Ngay_Lich', '')), 'Chi tiết': d.get('Chi_Tiet', '')
            } for d in nk]), hide_index=True, use_container_width=True, column_config={'Chi tiết': st.column_config.TextColumn(width="large")})
        else: st.info("Chưa có ghi nhận nào trong phạm vi này.")

# ==========================================
# KHU VỰC 7: THỐNG KÊ THÁNG
# ==========================================
@st.cache_data(ttl=120, show_spinner=False)
def doc_thong_ke(thang, _ban):
    """{ngày: số liệu} của tháng YYYY-MM."""
    if KHO: return KHO.doc_tk(thang)
    return {f[3:13]: doc_json_file(f) for f in sorted(os.listdir()) if re.fullmatch(rf'tk_{thang}-\d{{2}}\.json', f)}

def bang_thong_ke(tk):
    """Các bảng số liệu của một tháng, dựng từ lịch đã xếp."""
    luot = pd.DataFrame([[ngay, *l] for ngay, d in tk.items() for l in d['luot']], columns=['Ngay', 'Ma', 'Ten', 'Viec', 'Luot', 'Phut', 'TC'])
    luot['Kham'] = luot['Luot'].where(luot['Viec'] == xl.KHAM, 0)
    luot['TT'] = luot['Luot'] - luot['Kham']
    ten = luot.drop_duplicates('Ma', keep='last').set_index('Ma')['Ten']
    gio_tron = lambda c: (c / 60).round(1)
    ng = luot.groupby('Ngay')[['Kham', 'TT', 'TC']].sum()
    theo_ngay = pd.DataFrame({
        'Ngày': [f"{d[8:]}/{d[5:7]}" for d in ng.index], 'Thứ': [WEEKDAY_VN[datetime.strptime(d, "%Y-%m-%d").weekday()] for d in ng.index],
        'Số BN': [len(tk[d]['bn']) for d in ng.index], 'Lượt khám': ng['Kham'].values, 'Lượt thủ thuật': ng['TT'].values, 'Giờ tăng ca': gio_tron(ng['TC']).values})
    nv = luot.groupby('Ma').agg(Ngay=('Ngay', 'nunique'), Kham=('Kham', 'sum'), TT=('TT', 'sum'), Phut=('Phut', 'sum'), TC=('TC', 'sum')).sort_values('Phut', ascending=False)
    nhan_vien = pd.DataFrame({
        'Nhân viên': [ten[m] for m in nv.index], 'Mã': nv.index, 'Số ngày': nv['Ngay'].values, 'Lượt khám': nv['Kham'].values, 'Lượt thủ thuật': nv['TT'].values,
        'Giờ thao tác': gio_tron(nv['Phut']).values, 'Trong đó tăng ca (giờ)': gio_tron(nv['TC']).values})
    chi_tt = luot[luot['Viec'] != xl.KHAM]
    tt = chi_tt.groupby('Viec').agg(Luot=('Luot', 'sum'), Phut=('Phut', 'sum')).sort_values('Luot', ascending=False)
    thu_thuat = pd.DataFrame({'Thủ thuật': tt.index, 'Số lượt': tt['Luot'].values, 'Tỷ lệ (%)': (tt['Luot'] / max(1, tt['Luot'].sum()) * 100).round(1).values, 'Giờ thao tác': gio_tron(tt['Phut']).values})
    cheo = chi_tt.pivot_table(index='Viec', columns='Ma', values='Luot', aggfunc='sum', fill_value=0)
    cheo = cheo.reindex(index=tt.index, columns=[m for m in nv.index if m in cheo.columns]).rename(columns=ten.to_dict() if ten.is_unique else {})
    cheo = cheo.reset_index().rename(columns={'Viec': 'Thủ thuật'})
    phut_hc = sum(xl.phut(b) - xl.phut(a) for a, b in HC_RANGES)
    may = {}
    for d in tk.values():
        for m, (so_luot, phut, so_may) in d['may'].items():
            x = may.setdefault(m, [0, 0, 0]); x[0] += so_luot; x[1] += phut; x[2] += so_may * phut_hc
    may = pd.DataFrame([{'Máy': m, 'Số lượt': a, 'Giờ chạy': round(b / 60, 1), 'Công suất (%)': round(b / c * 100, 1) if c else None}
                        for m, (a, b, c) in sorted(may.items(), key=lambda x: -x[1][1])], columns=['Máy', 'Số lượt', 'Giờ chạy', 'Công suất (%)'])
    return {'Theo ngày': theo_ngay, 'Nhân viên': nhan_vien, 'Thủ thuật': thu_thuat, 'Nhân viên x thủ thuật': cheo, 'Máy': may}

def ve_cot(df, x, y, ngang=False):
    fig = px.bar(df, x=y if ngang else x, y=x if ngang else y, orientation='h' if ngang else 'v', color_discrete_sequence=['#0D9488'])
    fig.update_traces(marker_cornerradius=4, hovertemplate=f"<b>%{{{'y' if ngang else 'x'}}}</b><br>{y}: %{{{'x' if ngang else 'y'}}}<extra></extra>")
    fig.update_layout(font=dict(family="Be Vietnam Pro, sans-serif", color="#475569"), bargap=0.35, height=max(220, 34 * len(df) + 60) if ngang else 280,
                      plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    fig.update_xaxes(title="", gridcolor="#E2E8F0", showgrid=ngang, type='linear' if ngang else 'category')
    fig.update_yaxes(title="", gridcolor="#E2E8F0", showgrid=not ngang, autorange="reversed" if ngang else None)
    return fig

with st.container(border=True, key="sec_block_07"):
    section_header("07", "THỐNG KÊ THÁNG", "Theo lịch đã xếp", "#0D9488", accent="teal")
    if st.toggle(":material/bar_chart: Hiện thống kê", key="hien_thong_ke"):
        _thang_nay = date_str[:7]
        try:
            _cac_thang = KHO.thang_co_tk() if KHO else [f[3:10] for f in os.listdir() if re.fullmatch(r'tk_\d{4}-\d{2}-\d{2}\.json', f)]
            _cac_thang = sorted({*_cac_thang, _thang_nay}, reverse=True)
            tk_thang = st.selectbox("Tháng", options=_cac_thang, index=_cac_thang.index(_thang_nay), format_func=lambda t: f"Tháng {t[5:]}/{t[:4]}", key=f"tk_thang_{_thang_nay}")
            so_lieu = doc_thong_ke(tk_thang, st.session_state.get('sched_rev', 0)) if tk_thang else {}
        except Exception:
            so_lieu = None
            st.error("Chưa đọc được số liệu từ Neon, vui lòng thử lại sau ít phút.")
        if so_lieu:
            bang_tk = bang_thong_ke(so_lieu)
            _bn, _nv, _so_ngay = bang_tk['Theo ngày'], bang_tk['Nhân viên'], len(so_lieu)
            _tt = int(_bn['Lượt thủ thuật'].sum())
            _so_vn = lambda v: f"{v:,.0f}".replace(",", ".")
            for _cot, (_nhan, _gt, _phu) in zip(st.columns(5), (
                    ("Ngày có lịch", _so_vn(_so_ngay), None), ("Bệnh nhân", _so_vn(len({m for d in so_lieu.values() for m in d['bn']})), "Số BN khác nhau trong tháng, đếm theo mã BN"),
                    ("Lượt thủ thuật", _so_vn(_tt), f"Trung bình {_tt / _so_ngay:.0f} lượt mỗi ngày"), ("Lượt khám", _so_vn(int(_bn['Lượt khám'].sum())), None),
                    ("Giờ tăng ca", f"{_nv['Trong đó tăng ca (giờ)'].sum():.1f}".replace(".", ","), "Tổng giờ thao tác nằm ngoài ca của các nhân viên có tăng ca"))):
                _cot.metric(_nhan, _gt, help=_phu)
            for _tab, (_ten, _df) in zip(st.tabs(list(bang_tk)), bang_tk.items()):
                with _tab:
                    if _ten == 'Theo ngày':
                        st.markdown("**Lượt thủ thuật mỗi ngày**")
                        st.plotly_chart(ve_cot(_df, 'Ngày', 'Lượt thủ thuật'), use_container_width=True, key="tk_ngay")
                    elif _ten == 'Nhân viên':
                        st.markdown("**Giờ thao tác của từng người**")
                        st.plotly_chart(ve_cot(_df, 'Nhân viên', 'Giờ thao tác', True), use_container_width=True, key="tk_nv")
                    elif _ten == 'Máy':
                        st.caption("Công suất = thời gian máy đang gắn cho BN so với giờ hành chính của số máy hoạt động trong các ngày có dùng máy đó. Vượt 100% nghĩa là máy còn chạy ngoài giờ hành chính.")
                    st.dataframe(_df, hide_index=True, use_container_width=True, column_config={
                        'Công suất (%)': st.column_config.ProgressColumn("Công suất", min_value=0, max_value=100, format="%.1f%%")} if _ten == 'Máy' else None)
            _bo_tk = io.BytesIO()
            with pd.ExcelWriter(_bo_tk, engine='openpyxl') as _w:
                for _ten, _df in bang_tk.items():
                    _df.map(lambda v: safe_excel_cell(v) if isinstance(v, str) else v).rename(columns=safe_excel_cell).to_excel(_w, index=False, sheet_name=_ten)
            st.download_button(":material/download: Tải thống kê (Excel)", data=_bo_tk.getvalue(), file_name=f"ThongKe_YHCT_{tk_thang[5:]}{tk_thang[:4]}.xlsx")
            st.caption(f"Số liệu tính theo lịch đã xếp trong app, không phải số lượt thực tế đã làm. Lưu {THANG_GIU_THONG_KE} tháng, chỉ gồm mã BN, không có tên.")
        elif so_lieu is not None: st.info("Tháng này chưa có lịch nào được xếp.")

_footer_logo_html = f"<img src='{_LOGO_DATA_URI}' alt='reTIME' style='width:20px;height:20px;vertical-align:middle;margin-right:8px;border-radius:4px;'>" if _LOGO_DATA_URI else ""
st.markdown(f"""
<div class='retime-footer'>
    {_footer_logo_html}XÂY DỰNG BỞI <span style='color: #0284C7;'>BS. MAI HUỲNH NGỌC TÂN</span> — <span style='color: #7C3AED;'>BS. LÊ UYÊN PHƯƠNG VY</span>
</div>
""", unsafe_allow_html=True)
st.session_state.pop('cookie', None)      # lượt chạy đã xong trọn vẹn, trình duyệt đã nhận cookie
