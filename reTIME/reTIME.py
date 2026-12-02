import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
import io
import os
import json
import re
import hashlib
import hmac
import time
import base64
import unicodedata
from html import escape as html_escape
import streamlit.components.v1 as components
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
    page_icon = "⏱️"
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

_PWA_LOGO_JS = json.dumps(_LOGO_DATA_URI)
components.html(f"""
<script>
(function() {{
    const pWin = window.parent;
    const pDoc = pWin.document;
    const logoDataUri = {_PWA_LOGO_JS};

    // 1. Inject favicon, Apple Touch Icon & PWA manifest from logoreTIME.ico
    function upsertLink(id, rel, href, extraAttrs) {{
        let el = pDoc.getElementById(id);
        if (!el) {{
            el = pDoc.createElement('link');
            el.id = id;
            pDoc.head.appendChild(el);
        }}
        el.rel = rel;
        el.href = href;
        if (extraAttrs) {{
            Object.entries(extraAttrs).forEach(([k, v]) => el.setAttribute(k, v));
        }}
    }}
    function upsertMeta(id, name, content) {{
        let el = pDoc.getElementById(id);
        if (!el) {{
            el = pDoc.createElement('meta');
            el.id = id;
            el.name = name;
            pDoc.head.appendChild(el);
        }}
        el.content = content;
    }}

    const staticBase = (
        (pWin.location.pathname && pWin.location.pathname.includes('/~/+/')) ||
        (pWin.location.hostname && pWin.location.hostname.endsWith('.streamlit.app'))
    ) ? '/~/+/app/static' : '/app/static';

    upsertLink('retime-pwa-manifest', 'manifest', staticBase + '/manifest.json');
    upsertLink('retime-favicon', 'icon', staticBase + '/favicon.png', {{ type: 'image/png', sizes: '48x48' }});
    upsertLink('retime-shortcut-icon', 'shortcut icon', staticBase + '/favicon.png');
    upsertLink('retime-apple-icon', 'apple-touch-icon', staticBase + '/apple-touch-icon.png', {{ sizes: '180x180' }});
    upsertMeta('retime-meta-capable', 'apple-mobile-web-app-capable', 'yes');
    upsertMeta('retime-meta-mob-capable', 'mobile-web-app-capable', 'yes');
    upsertMeta('retime-meta-title', 'apple-mobile-web-app-title', 'reTIME');
    upsertMeta('retime-meta-status', 'apple-mobile-web-app-status-bar-style', 'default');
    upsertMeta('retime-meta-theme', 'theme-color', '#0284C7');

    // 2. Enter-to-Tab keyboard navigation
    if (!pDoc.getElementById('enter-to-tab-script')) {{
        const script = pDoc.createElement('script');
        script.id = 'enter-to-tab-script';
        script.innerHTML = `
            document.addEventListener('keydown', function(e) {{
                if (e.key === 'Enter') {{
                    const active = document.activeElement;
                    if (active && active.tagName === 'BUTTON') return;
                    if (active && active.tagName === 'INPUT' && active.getAttribute('role') !== 'combobox') {{
                        e.preventDefault();
                        e.stopPropagation();
                        const elements = Array.from(document.querySelectorAll('input:not([disabled]), div[data-baseweb="select"] input, button:not([disabled])'));
                        const index = elements.indexOf(active);
                        if (index > -1 && index < elements.length - 1) {{
                            elements[index + 1].focus();
                        }}
                    }}
                }}
            }}, true);
        `;
        pDoc.head.appendChild(script);
    }}

    // 3. PWA Install detection, prompt & instructions modal
    pWin.__retimeIsStandalone = function() {{
        return (
            (pWin.matchMedia && (
                pWin.matchMedia('(display-mode: standalone)').matches ||
                pWin.matchMedia('(display-mode: fullscreen)').matches ||
                pWin.matchMedia('(display-mode: minimal-ui)').matches
            )) ||
            pWin.navigator.standalone === true ||
            (pDoc.referrer && pDoc.referrer.startsWith('android-app://')) ||
            pWin.__retimeAppInstalled === true
        );
    }};

    pWin.__retimeShowInstallModal = function() {{
        const existing = pDoc.getElementById('retime-pwa-modal-overlay');
        if (existing) existing.remove();

        const ua = (pWin.navigator.userAgent || '').toLowerCase();
        const isIOS = /iphone|ipad|ipod/.test(ua) || (pWin.navigator.platform === 'MacIntel' && pWin.navigator.maxTouchPoints > 1);
        const isAndroid = /android/.test(ua);

        let stepsHtml = '';
        if (isIOS) {{
            stepsHtml = `
                <ol style="margin:10px 0 0 18px;padding:0;line-height:1.7;color:#334155;font-size:0.92rem;">
                    <li>Bấm biểu tượng <b>Chia sẻ (Share ⬆️)</b> ở thanh dưới cùng trình duyệt Safari.</li>
                    <li>Cuộn xuống và chọn <b>"Thêm vào MH chính" (Add to Home Screen)</b>.</li>
                    <li>Bấm <b>"Thêm" (Add)</b> ở góc trên bên phải. Sau đó mở <b>reTIME</b> trực tiếp từ màn hình chính!</li>
                </ol>`;
        }} else if (isAndroid) {{
            stepsHtml = `
                <ol style="margin:10px 0 0 18px;padding:0;line-height:1.7;color:#334155;font-size:0.92rem;">
                    <li>Bấm biểu tượng menu <b>⋮</b> ở góc trên bên phải trình duyệt Chrome/Edge.</li>
                    <li>Chọn <b>"Cài đặt ứng dụng"</b> hoặc <b>"Thêm vào màn hình chính"</b>.</li>
                    <li>Bấm <b>"Cài đặt"</b> để tạo biểu tượng <b>reTIME</b> trên màn hình điện thoại.</li>
                </ol>`;
        }} else {{
            stepsHtml = `
                <ol style="margin:10px 0 0 18px;padding:0;line-height:1.7;color:#334155;font-size:0.92rem;">
                    <li>Bấm biểu tượng <b>Cài đặt (⊕ / màn hình có mũi tên)</b> ở phía bên phải thanh địa chỉ Chrome/Edge.</li>
                    <li>Hoặc bấm menu <b>⋮</b> → <b>Truyền, lưu và chia sẻ</b> → <b>Cài đặt trang dưới dạng ứng dụng</b>.</li>
                    <li>Bấm <b>"Cài đặt"</b> để mở <b>reTIME</b> như ứng dụng độc lập trên máy tính.</li>
                </ol>`;
        }}

        const iconHtml = logoDataUri
            ? `<img src="${{logoDataUri}}" alt="reTIME" style="width:44px;height:44px;border-radius:10px;object-fit:contain;box-shadow:0 2px 8px rgba(2,132,199,0.2);">`
            : '';

        const overlay = pDoc.createElement('div');
        overlay.id = 'retime-pwa-modal-overlay';
        overlay.style.cssText = 'position:fixed;inset:0;background:rgba(15,23,42,0.52);z-index:999999;display:flex;align-items:center;justify-content:center;padding:16px;backdrop-filter:blur(2px);';
        overlay.innerHTML = `
            <div style="background:#FFFFFF;border-radius:16px;max-width:440px;width:100%;padding:22px 24px;box-shadow:0 20px 50px rgba(15,23,42,0.25);border:1px solid #BAE6FD;font-family:'Be Vietnam Pro',sans-serif;">
                <div style="display:flex;align-items:center;gap:12px;margin-bottom:10px;">
                    ${{iconHtml}}
                    <div>
                        <div style="font-size:1.08rem;font-weight:800;color:#0F172A;">Cài đặt ứng dụng reTIME</div>
                        <div style="font-size:0.82rem;color:#64748B;">Thêm biểu tượng ra màn hình chính để mở nhanh</div>
                    </div>
                </div>
                ${{stepsHtml}}
                <div style="margin-top:16px;display:flex;justify-content:flex-end;">
                    <button id="retime-pwa-modal-close" style="background:#0284C7;color:#FFFFFF;border:none;border-radius:10px;padding:8px 18px;font-weight:700;font-size:0.88rem;cursor:pointer;">Đã hiểu</button>
                </div>
            </div>
        `;
        overlay.addEventListener('click', function(ev) {{
            if (ev.target === overlay) overlay.remove();
        }});
        pDoc.body.appendChild(overlay);
        const closeBtn = pDoc.getElementById('retime-pwa-modal-close');
        if (closeBtn) closeBtn.addEventListener('click', () => overlay.remove());
    }};

    pWin.__retimeTriggerInstall = async function() {{
        const promptEvt = pWin.__retimeDeferredPrompt;
        if (promptEvt) {{
            try {{
                promptEvt.prompt();
                const choice = await promptEvt.userChoice;
                if (choice && choice.outcome === 'accepted') {{
                    pWin.__retimeAppInstalled = true;
                    pWin.__retimeDeferredPrompt = null;
                    pWin.__retimeSyncInstallBtn();
                }}
                return;
            }} catch (err) {{}}
        }}
        pWin.__retimeShowInstallModal();
    }};

    pWin.__retimeSyncInstallBtn = function() {{
        const btn = pDoc.getElementById('retime-install-btn');
        if (!btn) return;
        if (pWin.__retimeIsStandalone()) {{
            btn.style.display = 'none';
        }} else {{
            btn.style.display = 'inline-flex';
            if (!btn.dataset.retimeBound) {{
                btn.dataset.retimeBound = '1';
                btn.addEventListener('click', function(ev) {{
                    ev.preventDefault();
                    pWin.__retimeTriggerInstall();
                }});
            }}
        }}
    }};

    if (!pWin.__retimePwaInit) {{
        pWin.__retimePwaInit = true;
        pWin.addEventListener('beforeinstallprompt', function(e) {{
            e.preventDefault();
            pWin.__retimeDeferredPrompt = e;
            pWin.__retimeSyncInstallBtn();
        }});
        pWin.addEventListener('appinstalled', function() {{
            pWin.__retimeAppInstalled = true;
            pWin.__retimeDeferredPrompt = null;
            pWin.__retimeSyncInstallBtn();
        }});
        if (pWin.matchMedia) {{
            const mq = pWin.matchMedia('(display-mode: standalone)');
            if (mq.addEventListener) mq.addEventListener('change', pWin.__retimeSyncInstallBtn);
        }}
        const obs = new MutationObserver(function() {{
            pWin.__retimeSyncInstallBtn();
        }});
        obs.observe(pDoc.body, {{ childList: true, subtree: true }});
    }}

    pWin.__retimeSyncInstallBtn();
}})();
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

    /* Hero Header */
    .retime-hero {
        background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 60%, #ECFEFF 100%);
        border: 1px solid #BAE6FD;
        border-radius: 16px;
        padding: 20px 26px;
        margin-bottom: 18px;
        box-shadow: 0 4px 16px rgba(2, 132, 199, 0.08);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 14px;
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
    .hero-badges {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 6px 12px;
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
    .pill-admin { background: #EEF2FF; color: #3730A3; border-color: #C7D2FE; }
    .pill-staff { background: #F1F5F9; color: #334155; border-color: #CBD5E1; }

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
        padding: 7px 14px;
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

    /* Prominent Date Input */
    div[data-testid="stDateInput"] {
        background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
        padding: 10px 16px;
        border-radius: 12px;
        border: 1.5px solid #38BDF8 !important;
        box-shadow: 0 2px 8px rgba(2, 132, 199, 0.12);
    }
    div[data-testid="stDateInput"] label p {
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        color: #0369A1 !important;
        margin-bottom: 4px !important;
    }
    div[data-testid="stDateInput"] input {
        font-size: 1.15rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        background-color: #FFFFFF !important;
        border: 1px solid #BAE6FD !important;
        border-radius: 8px !important;
        height: 42px !important;
        font-variant-numeric: tabular-nums;
    }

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
DATA_RETENTION_DAYS = 30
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

def hash_password(pw: str) -> str:
    return hashlib.sha256(str(pw).encode('utf-8')).hexdigest()

def cleanup_old_files():
    limit_date = datetime.today().date() - timedelta(days=DATA_RETENTION_DAYS)
    try:
        for f in os.listdir():
            if f.startswith(('ns_', 'bn_', 'sched_', 'may_')) and (f.endswith('.csv') or f.endswith('.json')):
                date_str = f.split('_')[1].split('.')[0]
                if datetime.strptime(date_str, "%Y-%m-%d").date() < limit_date: os.remove(f)
    except: pass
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
    prefix = f"BN{datetime.now().strftime('%d%m')}-"
    n = 1
    while f"{prefix}{n:02d}" in existing_codes: n += 1
    return f"{prefix}{n:02d}"

def parse_time_input(time_str):
    if hasattr(time_str, 'strftime') and not isinstance(time_str, str):
        try: return time_str.strftime("%H:%M")
        except: return ""
    if pd.isna(time_str): return ""
    time_str = str(time_str).strip().replace(';', ':')
    if not time_str or time_str.lower() in ['nan', 'none']: return ""
    if re.match(r'^\d{4}$', time_str): time_str = f"{time_str[:2]}:{time_str[2:]}"
    elif re.match(r'^\d{3}$', time_str): time_str = f"0{time_str[0]}:{time_str[1:]}"
    elif re.match(r'^\d{1,2}:\d{2}:\d{2}$', time_str): time_str = time_str[:-3]
    try:
        return datetime.strptime(time_str, "%H:%M").strftime("%H:%M")
    except:
        return ""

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

def section_header(num_str, title, tag="", color="#0284C7", accent="blue"):
    num_esc = html_escape(str(num_str), quote=True)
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
# KẾT NỐI GOOGLE SHEETS & LƯU TRỮ DỮ LIỆU
# ==========================================
USE_GSHEETS = False
try:
    from streamlit_gsheets import GSheetsConnection
    conn = st.connection("gsheets", type=GSheetsConnection)
    USE_GSHEETS = True
except Exception: USE_GSHEETS = False

def _upsert_gsheet_df(worksheet_name, df):
    if not USE_GSHEETS:
        return False, "Google Sheets chưa được cấu hình"
    try:
        conn.update(worksheet=worksheet_name, data=df)
        return True, ""
    except Exception as e_upd:
        try:
            conn.create(worksheet=worksheet_name, data=df)
            return True, ""
        except Exception as e_crt:
            return False, f"update: {e_upd} | create: {e_crt}"

def update_gsheets_safe(worksheet_name, df_day, date_str):
    if not USE_GSHEETS: return
    try:
        try:
            df_all = conn.read(worksheet=worksheet_name, ttl=0)
            if df_all is None or df_all.empty or 'Date' not in df_all.columns:
                df_all = pd.DataFrame(columns=['Date'] + list(df_day.columns))
        except Exception:
            df_all = pd.DataFrame(columns=['Date'] + list(df_day.columns))

        limit_date_str = (datetime.today().date() - timedelta(days=DATA_RETENTION_DAYS)).strftime("%Y-%m-%d")
        df_all = df_all[df_all['Date'].astype(str) >= limit_date_str]
        df_all = df_all[df_all['Date'].astype(str) != date_str]

        df_new = df_day.copy()
        if not df_new.empty:
            df_new['Date'] = date_str
            df_all = pd.concat([df_all, df_new], ignore_index=True)

        _upsert_gsheet_df(worksheet_name, df_all)
    except Exception:
        pass

def get_data_from_db(worksheet_name, target_date_str):
    if not USE_GSHEETS: return None
    try:
        df_all = conn.read(worksheet=worksheet_name, ttl=0)
        if df_all.empty or 'Date' not in df_all.columns: return None
        df_day = df_all[df_all['Date'] == target_date_str]
        if df_day.empty: return None
        return df_day.drop(columns=['Date'])
    except: return None

def get_fallback_from_db(worksheet_name, target_date):
    if not USE_GSHEETS: return None
    target_date_str = target_date.strftime("%Y-%m-%d")
    try:
        df_all = conn.read(worksheet=worksheet_name, ttl=0)
        if df_all.empty or 'Date' not in df_all.columns: return None
        df_past = df_all[df_all['Date'] < target_date_str].sort_values(by='Date', ascending=False)
        if df_past.empty: return None
        latest_date = df_past.iloc[0]['Date']
        return df_past[df_past['Date'] == latest_date].drop(columns=['Date'])
    except: return None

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
        ten = clean_str(r.get('Ten_Thu_Thuat', ''))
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
        "admin_user": "admin",
        "admin_password_hash": "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9",
        "is_default_pw": True,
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
        "admin_user": clean_str(raw.get("admin_user", "admin")) or "admin",
        "admin_password_hash": clean_str(raw.get("admin_password_hash")) or default_cfg["admin_password_hash"],
        "is_default_pw": bool(raw.get("is_default_pw", True)),
        "updated_at": clean_str(raw.get("updated_at", "")),
        "rules": merged_rules,
        "machine_defaults": cleaned_mach,
        "thong_so": df_ts.to_dict('records'),
    }

def _load_admin_config_from_gsheets():
    if not USE_GSHEETS: return None
    try:
        df_cfg = conn.read(worksheet="CauHinhAdmin", ttl=0)
        if df_cfg is not None and not df_cfg.empty and 'Config_JSON' in df_cfg.columns:
            raw_json = clean_str(df_cfg.iloc[0]['Config_JSON'])
            if raw_json:
                return json.loads(raw_json)
    except Exception:
        pass
    return None

def _save_admin_config_to_gsheets(cfg):
    if not USE_GSHEETS:
        return False, "Chế độ Offline (chưa kết nối Google Sheets)"
    try:
        df_cfg = pd.DataFrame([{
            'Updated_At': cfg.get('updated_at', ''),
            'Config_JSON': json.dumps(cfg, ensure_ascii=False)
        }])
        return _upsert_gsheet_df("CauHinhAdmin", df_cfg)
    except Exception as e:
        return False, str(e)

def load_admin_config():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(current_dir, ADMIN_CONFIG_FILE)
    default_cfg = build_default_admin_config()
    local_raw = None
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, 'r', encoding='utf-8') as f:
                local_raw = json.load(f)
        except Exception:
            local_raw = None
    cloud_raw = _load_admin_config_from_gsheets()
    chosen_raw = None
    if local_raw and cloud_raw:
        t_loc = clean_str(local_raw.get("updated_at", ""))
        t_cld = clean_str(cloud_raw.get("updated_at", ""))
        chosen_raw = cloud_raw if (t_cld and (not t_loc or t_cld >= t_loc)) else local_raw
    else:
        chosen_raw = cloud_raw or local_raw
    if chosen_raw:
        parsed = _parse_raw_admin_config(chosen_raw, default_cfg)
        try:
            with open(cfg_path, 'w', encoding='utf-8') as f:
                json.dump(parsed, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        if USE_GSHEETS and cloud_raw is None:
            if not parsed.get("updated_at"):
                parsed["updated_at"] = datetime.now().isoformat(timespec="seconds")
            _save_admin_config_to_gsheets(parsed)
        return parsed
    try:
        with open(cfg_path, 'w', encoding='utf-8') as f:
            json.dump(default_cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    if USE_GSHEETS:
        default_cfg["updated_at"] = datetime.now().isoformat(timespec="seconds")
        _save_admin_config_to_gsheets(default_cfg)
    return default_cfg

def save_admin_config(cfg, sync_excel=True):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(current_dir, ADMIN_CONFIG_FILE)
    df_ts = normalize_thongso_df(pd.DataFrame(cfg.get("thong_so", [])))
    cfg["thong_so"] = df_ts.to_dict('records')
    cfg["updated_at"] = datetime.now().isoformat(timespec="seconds")
    try:
        with open(cfg_path, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    cloud_ok, cloud_err = _save_admin_config_to_gsheets(cfg)
    st.session_state.admin_cloud_ok = cloud_ok
    st.session_state.admin_cloud_err = cloud_err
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

if 'admin_cfg' not in st.session_state:
    st.session_state.admin_cfg = load_admin_config()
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

def save_ns_data_db(df, date_str):
    df_save = df.drop(columns=['STT']) if 'STT' in df.columns else df
    df_save.to_csv(f"ns_{date_str}.csv", index=False)
    update_gsheets_safe("NhanSu", df_save, date_str)

def save_bn_data_db(bn_list, date_str):
    with open(f"bn_{date_str}.json", 'w', encoding='utf-8') as f: json.dump(bn_list, f, ensure_ascii=False, indent=2)
    df = pd.DataFrame(bn_list)
    if df.empty: df = pd.DataFrame(columns=["Ma_BN", "Ten_BN", "BS_Kham", "Y_Lenh", "Created_At", "Gio_Ra_Vien", "Gio_Kham", "Kham_Benh", "Uu_Tien"])
    update_gsheets_safe("BenhNhan", df, date_str)

def save_sched_data_db(df, date_str):
    df.to_json(f"sched_{date_str}.json", orient='records', date_format='iso')
    update_gsheets_safe("LichTrinh", df, date_str)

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
    df_save.to_csv(f"may_{date_str}.csv", index=False)
    update_gsheets_safe("MayMoc", df_save, date_str)

def compute_sched_sig(may_df):
    caps = {str(r['Ten_May']).strip(): max(0, int(r['So_Luong'])) for _, r in may_df.iterrows()} if may_df is not None else {}
    return json.dumps({
        "rules": rules_cfg,
        "thong_so": df_thongso.to_dict('records'),
        "caps": caps
    }, ensure_ascii=False, sort_keys=True)

_ALT_DEFAULT_PW_HASH = "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918"

def verify_admin_login(user_inp, pass_inp):
    u = clean_str(user_inp)
    p = str(pass_inp)
    expected_u = clean_str(admin_cfg.get("admin_user", "admin"))
    u_ok = hmac.compare_digest(u.encode('utf-8'), expected_u.encode('utf-8'))
    p_hash = hash_password(p).encode('utf-8')
    stored_hash = clean_str(admin_cfg.get("admin_password_hash", "")).encode('utf-8')
    p_ok = hmac.compare_digest(p_hash, stored_hash)
    if admin_cfg.get("is_default_pw", True):
        p_ok = p_ok or hmac.compare_digest(p_hash, _ALT_DEFAULT_PW_HASH.encode('utf-8'))
    return u_ok and p_ok

def attempt_admin_login(user_inp, pass_inp):
    now_ts = time.time()
    lock_until = float(st.session_state.get('login_lock_until', 0.0))
    if now_ts < lock_until:
        wait_sec = max(1, int(lock_until - now_ts))
        return False, f"Quá nhiều lần đăng nhập sai. Vui lòng thử lại sau {wait_sec} giây."
    if verify_admin_login(user_inp, pass_inp):
        st.session_state.login_fail_count = 0
        st.session_state.login_lock_until = 0.0
        return True, ""
    fails = int(st.session_state.get('login_fail_count', 0)) + 1
    if fails >= 5:
        st.session_state.login_fail_count = 0
        st.session_state.login_lock_until = now_ts + 30.0
        return False, "Đăng nhập sai quá 5 lần. Tài khoản tạm khóa 30 giây."
    st.session_state.login_fail_count = fails
    return False, "Sai tài khoản hoặc mật khẩu!"

# ==========================================
# HEADER & THANH CÔNG CỤ CHÍNH
# ==========================================
sync_pill = "<span class='status-pill pill-online'>🟢 Google Sheets Online</span>" if USE_GSHEETS else "<span class='status-pill pill-offline'>🟡 Lưu nội bộ (Offline)</span>"
role_pill = "<span class='status-pill pill-admin'>🛡️ Admin đã đăng nhập</span>" if st.session_state.is_admin else "<span class='status-pill pill-staff'>👤 Chế độ Vận hành</span>"
hero_logo_html = f"<img src='{_LOGO_DATA_URI}' alt='reTIME' class='retime-hero-logo'>" if _LOGO_DATA_URI else ""

st.markdown(f"""
<div class='retime-hero'>
    <div class='retime-hero-left'>
        {hero_logo_html}
        <div>
            <h1 class='retime-brand'>
                <span style='color:#E11D48;'>re</span><span style='color:#0284C7;'>TIME</span>
                <span style='color:#0F172A;'> — Tối ưu Lịch Điều trị YHCT</span>
            </h1>
        </div>
    </div>
    <div class='hero-badges'>
        <button id='retime-install-btn' type='button' class='retime-install-btn' title='Cài đặt reTIME thành ứng dụng trên điện thoại / máy tính'>📲 Cài đặt app</button>
        {sync_pill}
        {role_pill}
    </div>
</div>
""", unsafe_allow_html=True)

# Sidebar đăng nhập Admin & Xem nhanh quy tắc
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
    st.markdown("### 🔐 Quản trị viên")
    if st.session_state.is_admin:
        st.success(f"Đang đăng nhập: **{admin_cfg['admin_user']}**")
        st.caption("Bạn có quyền chỉnh sửa thời gian thủ thuật, thời gian chờ, quy tắc khám và cấu hình máy mặc định.")
        if st.button("🚪 Đăng xuất", key="sb_admin_logout", use_container_width=True):
            st.session_state.is_admin = False
            st.rerun()
    else:
        with st.form("sb_admin_login_form"):
            sb_u = st.text_input("Tài khoản", value="", placeholder="Nhập tài khoản...", key="sb_admin_user")
            sb_p = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu...", key="sb_admin_pass")
            if st.form_submit_button("🔓 Đăng nhập Admin", type="primary", use_container_width=True):
                ok_login, err_login = attempt_admin_login(sb_u, sb_p)
                if ok_login:
                    st.session_state.is_admin = True
                    st.session_state.admin_login_msg = ""
                    st.rerun()
                else:
                    st.error(err_login)

    st.divider()
    st.markdown("### 📐 Quy tắc hiện tại")
    st.markdown(f"""
    - **Khám bệnh:** {TG_KHAM} phút/BN
    - **Chờ sau khám:** {TG_SAU_KHAM} phút
    - **Nghỉ chuyển ca:** {TG_BUFFER} phút
    - **Nghỉ trưa:** {LUNCH_START} – {LUNCH_END}
    - **Xếp sau cùng:** {', '.join(sorted(tt_last_set)) or 'Không có'}
    """)

# Thanh công cụ chọn ngày, popover Admin & làm mới
col_date, col_admin_pop, col_btn = st.columns([3.8, 3.2, 2.2])
with col_date:
    selected_date = st.date_input(
        "📅 Chọn Ngày làm việc",
        value=st.session_state.get('selected_date', datetime.today().date()),
        format="DD/MM/YYYY",
        key="main_date"
    )
date_str = selected_date.strftime("%Y-%m-%d")

with col_admin_pop:
    st.write("<div style='margin-top: 26px;'></div>", unsafe_allow_html=True)
    pop_label = "🛡️ Tài khoản Admin (Đang bật)" if st.session_state.is_admin else "🔐 Đăng nhập Admin"
    with st.popover(pop_label, use_container_width=True):
        if st.session_state.is_admin:
            st.success(f"Đã đăng nhập với quyền Quản trị viên (**{admin_cfg['admin_user']}**).")
            st.caption("Kéo xuống để chỉnh sửa thông số thủ thuật, thời gian chờ và số lượng máy.")
            if st.button("🚪 Đăng xuất tài khoản Admin", key="top_admin_logout", type="secondary", use_container_width=True):
                st.session_state.is_admin = False
                st.rerun()
        else:
            st.markdown("**Đăng nhập quyền Quản trị**")
            with st.form("top_admin_login_form"):
                top_u = st.text_input("Tên đăng nhập", value="", placeholder="Nhập tài khoản...", key="top_admin_user")
                top_p = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu...", key="top_admin_pass")
                if st.form_submit_button("🔓 Đăng nhập ngay", type="primary", use_container_width=True):
                    ok_login, err_login = attempt_admin_login(top_u, top_p)
                    if ok_login:
                        st.session_state.is_admin = True
                        st.rerun()
                    else:
                        st.error(err_login)

with col_btn:
    st.write("<div style='margin-top: 26px;'></div>", unsafe_allow_html=True)
    if st.button("🔄 Làm mới dữ liệu ngày", type="secondary", use_container_width=True):
        if os.path.exists(f"sched_{date_str}.json"): os.remove(f"sched_{date_str}.json")
        with open(f"bn_{date_str}.json", 'w', encoding='utf-8') as f:
            json.dump([], f, ensure_ascii=False, indent=2)
        if USE_GSHEETS:
            update_gsheets_safe("BenhNhan", pd.DataFrame(), date_str)
            update_gsheets_safe("LichTrinh", pd.DataFrame(), date_str)
        st.session_state.bn_list = []
        if 'df_schedule' in st.session_state: del st.session_state['df_schedule']
        st.session_state.unscheduled_logs = []
        st.rerun()

# ==========================================
# NẠP DỮ LIỆU THEO NGÀY LÀM VIỆC
# ==========================================
if 'selected_date' not in st.session_state or st.session_state.selected_date != selected_date:
    st.session_state.selected_date = selected_date

    if os.path.exists(f"ns_{date_str}.csv"): st.session_state.ns_data = pd.read_csv(f"ns_{date_str}.csv")
    else:
        db_data = get_data_from_db("NhanSu", date_str)
        if db_data is not None: st.session_state.ns_data = db_data
        else:
            fb_ns = get_fallback_file('ns', 'csv', selected_date)
            if fb_ns: st.session_state.ns_data = pd.read_csv(fb_ns)
            else:
                fb_db = get_fallback_from_db("NhanSu", selected_date)
                if fb_db is not None: st.session_state.ns_data = fb_db
                else: st.session_state.ns_data = get_default_ns()

    st.session_state.ns_data = normalize_ns(st.session_state.ns_data)
    st.session_state.ns_ver = st.session_state.get('ns_ver', 0) + 1

    if os.path.exists(f"may_{date_str}.csv"): st.session_state.may_data = pd.read_csv(f"may_{date_str}.csv")
    else:
        db_may = get_data_from_db("MayMoc", date_str)
        if db_may is not None: st.session_state.may_data = db_may
        else:
            fb_may = get_fallback_file('may', 'csv', selected_date)
            if fb_may: st.session_state.may_data = pd.read_csv(fb_may)
            else:
                fb_db_may = get_fallback_from_db("MayMoc", selected_date)
                if fb_db_may is not None: st.session_state.may_data = fb_db_may
                else: st.session_state.may_data = get_default_may()
    st.session_state.may_data = normalize_may(st.session_state.may_data)
    st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
    st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
    st.session_state.sched_config_sig = compute_sched_sig(st.session_state.may_data)

    if os.path.exists(f"bn_{date_str}.json"):
        with open(f"bn_{date_str}.json", 'r', encoding='utf-8') as f: st.session_state.bn_list = sanitize_bn_list(json.load(f))
    else:
        db_data = get_data_from_db("BenhNhan", date_str)
        if db_data is not None: st.session_state.bn_list = sanitize_bn_list(db_data.to_dict('records'))
        else:
            fb_bn = get_fallback_file('bn', 'json', selected_date)
            if fb_bn:
                with open(fb_bn, 'r', encoding='utf-8') as f: st.session_state.bn_list = sanitize_bn_list(json.load(f))
            else:
                fb_db = get_fallback_from_db("BenhNhan", selected_date)
                if fb_db is not None: st.session_state.bn_list = sanitize_bn_list(fb_db.to_dict('records'))
                else: st.session_state.bn_list = []
            for bn in st.session_state.bn_list: bn['Kham_Benh'] = selected_date.weekday() < 5

    if os.path.exists(f"sched_{date_str}.json"):
        st.session_state.df_schedule = pd.read_json(f"sched_{date_str}.json", orient='records')
        if not st.session_state.df_schedule.empty:
            st.session_state.df_schedule['Start'] = pd.to_datetime(st.session_state.df_schedule['Start'])
            st.session_state.df_schedule['Finish'] = pd.to_datetime(st.session_state.df_schedule['Finish'])
    else:
        db_data = get_data_from_db("LichTrinh", date_str)
        if db_data is not None and not db_data.empty:
            st.session_state.df_schedule = db_data
            st.session_state.df_schedule['Start'] = pd.to_datetime(st.session_state.df_schedule['Start'])
            st.session_state.df_schedule['Finish'] = pd.to_datetime(st.session_state.df_schedule['Finish'])
        else:
            fb_sched = get_fallback_file('sched', 'json', selected_date)
            if fb_sched and len(st.session_state.bn_list) > 0:
                try:
                    df_fb = pd.read_json(fb_sched, orient='records')
                    if not df_fb.empty:
                        df_fb['Start'] = pd.to_datetime(df_fb['Start']).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                        df_fb['Finish'] = pd.to_datetime(df_fb['Finish']).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                        st.session_state.df_schedule = df_fb
                    elif 'df_schedule' in st.session_state: del st.session_state['df_schedule']
                except:
                    if 'df_schedule' in st.session_state: del st.session_state['df_schedule']
            else:
                fb_db = get_fallback_from_db("LichTrinh", selected_date)
                if fb_db is not None and not fb_db.empty and len(st.session_state.bn_list) > 0:
                    try:
                        fb_db['Start'] = pd.to_datetime(fb_db['Start']).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                        fb_db['Finish'] = pd.to_datetime(fb_db['Finish']).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                        st.session_state.df_schedule = fb_db
                    except:
                        if 'df_schedule' in st.session_state: del st.session_state['df_schedule']
                elif 'df_schedule' in st.session_state: del st.session_state['df_schedule']

    st.rerun()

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
        <div class='kpi-label'>👩‍⚕️ Nhân sự trực hôm nay</div>
        <div class='kpi-value'>{_n_bs + _n_ktv} người</div>
        <div class='kpi-sub'>{_n_bs} Bác sĩ · {_n_ktv} Kỹ thuật viên</div>
    </div>
    <div class='kpi-card kpi-teal'>
        <div class='kpi-label'>🎛️ Thiết bị sẵn sàng</div>
        <div class='kpi-value'>{_tot_may} / {_def_may} máy</div>
        <div class='kpi-sub'>{"⚠️ " + str(_zero_may) + " loại máy tạm ngưng" if _zero_may > 0 else "✅ Tất cả máy đang hoạt động"}</div>
    </div>
    <div class='kpi-card kpi-amber'>
        <div class='kpi-label'>🛏️ Bệnh nhân điều trị</div>
        <div class='kpi-value'>{_tot_bn} BN</div>
        <div class='kpi-sub'>{_kham_bn} BN có khám · {_tot_bn - _kham_bn} chỉ thủ thuật</div>
    </div>
    <div class='kpi-card kpi-indigo'>
        <div class='kpi-label'>⏱️ Quy tắc xếp lịch</div>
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
    _c_err = st.session_state.pop('admin_cloud_err', "")
    if USE_GSHEETS and _c_ok is True:
        st.success(f"{_save_msg} ☁️ Đã đồng bộ lên Google Sheets (không bị mất khi khởi động lại).")
    elif USE_GSHEETS and _c_ok is False:
        st.warning(f"{_save_msg} ⚠️ Chưa đồng bộ được lên Google Sheets: {_c_err}")
    else:
        st.success(_save_msg)

if st.session_state.is_admin:
    with st.container(border=True, key="sec_block_admin"):
        section_header("ADMIN", "CÀI ĐẶT HỆ THỐNG (QUẢN TRỊ VIÊN)", "Admin mới chỉnh sửa được", "#4F46E5", accent="indigo")
        tab_tt, tab_may, tab_rule = st.tabs([
            "🩺 Thông số Thủ thuật & Thời gian",
            "🎛️ Số lượng Máy",
            "⏱️ Quy tắc Xếp lịch & Tài khoản"
        ])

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
            if st.button("💾 Lưu cấu hình Thủ thuật", type="primary", key="admin_save_ts"):
                df_clean = normalize_thongso_df(edited_ts.drop(columns=['STT', 'Tong_Thoi_Gian'], errors='ignore'))
                new_cfg = dict(admin_cfg)
                new_cfg["thong_so"] = df_clean.to_dict('records')
                err = save_admin_config(new_cfg, sync_excel=True)
                st.session_state.admin_cfg = new_cfg
                st.session_state.admin_ver = st.session_state.get('admin_ver', 0) + 1
                st.session_state.may_data = normalize_may(st.session_state.may_data, cfg=new_cfg)
                st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                msg = "✅ Đã lưu thông số Thủ thuật làm mặc định. Thuật toán sẽ xếp lịch theo cấu hình mới này."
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
            if col_am2.button("💾 Lưu cấu hình Máy mặc định", type="primary", use_container_width=True, key="admin_save_may"):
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
                st.session_state.admin_save_msg = "✅ Đã lưu số lượng máy mặc định mới (không tự reset lại)."
                st.rerun()

        with tab_rule:
            col_r1, col_r2 = st.columns(2)
            with col_r1:
                st.markdown("**⏱️ Quy tắc Thời gian Xếp lịch**")
                in_tg_kham = st.number_input("Thời gian Khám bệnh (phút / BN)", min_value=1, max_value=60, value=TG_KHAM, step=1, key="adm_tg_kham")
                in_tg_sau_kham = st.number_input("Thời gian chờ sau khám bệnh trước khi làm thủ thuật (phút)", min_value=0, max_value=60, value=TG_SAU_KHAM, step=1, key="adm_tg_sau_kham")
                in_tg_buffer = st.number_input("Thời gian chuyển tiếp giữa 2 lượt thủ thuật (phút)", min_value=0, max_value=30, value=TG_BUFFER, step=1, key="adm_tg_buf")
                in_lunch_s = st.text_input("Bắt đầu nghỉ trưa (HH:MM)", value=LUNCH_START, key="adm_ls")
                in_lunch_e = st.text_input("Kết thúc nghỉ trưa (HH:MM)", value=LUNCH_END, key="adm_le")

            with col_r2:
                st.markdown("**🕒 Khung giờ Ca làm việc mặc định**")
                in_sang_s = st.text_input("Ca Sáng — Bắt đầu", value=CA_DEFAULTS["Sáng"][0], key="adm_ss")
                in_sang_e = st.text_input("Ca Sáng — Tan ca", value=CA_DEFAULTS["Sáng"][1], key="adm_se")
                in_chieu_s = st.text_input("Ca Chiều — Bắt đầu", value=CA_DEFAULTS["Chiều"][0], key="adm_cs")
                in_chieu_e = st.text_input("Ca Chiều — Tan ca", value=CA_DEFAULTS["Chiều"][1], key="adm_ce")
                in_ngay_s = st.text_input("Ca Cả ngày — Bắt đầu", value=CA_DEFAULTS["Cả ngày"][0], key="adm_ns")
                in_ngay_e = st.text_input("Ca Cả ngày — Tan ca", value=CA_DEFAULTS["Cả ngày"][1], key="adm_ne")
                in_ot_def = st.text_input("Khung Tăng ca mặc định", value=DEFAULT_OT, key="adm_ot")

            col_rb1, col_rb2 = st.columns([2, 1])
            if col_rb1.button("💾 Lưu Quy tắc Thời gian", type="primary", use_container_width=True, key="admin_save_rules"):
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
                st.session_state.admin_save_msg = "✅ Đã cập nhật Quy tắc thời gian xếp lịch!"
                st.rerun()

            if col_rb2.button("🔄 Khôi phục thông số chuẩn", type="secondary", use_container_width=True, key="admin_reset_all"):
                reset_cfg = {
                    "admin_user": admin_cfg.get("admin_user", "admin"),
                    "admin_password_hash": admin_cfg.get("admin_password_hash", "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9"),
                    "is_default_pw": admin_cfg.get("is_default_pw", True),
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
                st.session_state.admin_save_msg = "✅ Đã khôi phục toàn bộ thông số thủ thuật, máy móc và quy tắc thời gian về chuẩn mặc định."
                st.rerun()

            st.divider()
            st.markdown("**🔑 Đổi mật khẩu Admin**")
            with st.form("admin_change_pw_form"):
                c_pw1, c_pw2, c_pw3 = st.columns(3)
                old_pw = c_pw1.text_input("Mật khẩu hiện tại", type="password", key="adm_old_pw")
                new_pw = c_pw2.text_input("Mật khẩu mới", type="password", key="adm_new_pw")
                cnf_pw = c_pw3.text_input("Xác nhận mật khẩu mới", type="password", key="adm_cnf_pw")
                if st.form_submit_button("Cập nhật mật khẩu", type="secondary"):
                    if not verify_admin_login(admin_cfg.get("admin_user", "admin"), old_pw):
                        st.error("Mật khẩu hiện tại không đúng!")
                    elif len(new_pw) < 4:
                        st.error("Mật khẩu mới cần ít nhất 4 ký tự!")
                    elif new_pw != cnf_pw:
                        st.error("Xác nhận mật khẩu chưa khớp!")
                    else:
                        new_cfg = dict(admin_cfg)
                        new_cfg["admin_password_hash"] = hash_password(new_pw)
                        new_cfg["is_default_pw"] = False
                        save_admin_config(new_cfg, sync_excel=False)
                        st.session_state.admin_cfg = new_cfg
                        st.success("✅ Đã đổi mật khẩu Admin thành công!")
else:
    with st.expander("📋 Tra cứu nhanh Danh mục Thủ thuật & Quy tắc Thời gian"):
        df_ro = df_thongso.copy()
        df_ro['Tổng (phút)'] = df_ro['Thoi_Gian_Thao_Tac_Phut'] + df_ro['Thoi_Gian_Cho_Phut']
        df_ro['Thứ tự'] = df_ro['Xep_Cuoi'].map(lambda x: "⏳ Xếp sau các thủ thuật khác" if x else "Bình thường")
        df_ro_view = df_ro[['Ma_Thu_Thuat', 'Ten_Thu_Thuat', 'Thoi_Gian_Thao_Tac_Phut', 'Thoi_Gian_Cho_Phut', 'Tổng (phút)', 'Nguoi_Phu_Trach', 'Yeu_Cau_May_Moc', 'Thứ tự']].rename(
            columns={
                'Ma_Thu_Thuat': 'Mã', 'Ten_Thu_Thuat': 'Tên thủ thuật',
                'Thoi_Gian_Thao_Tac_Phut': 'Thao tác (p)', 'Thoi_Gian_Cho_Phut': 'Chờ (p)',
                'Nguoi_Phu_Trach': 'Phụ trách', 'Yeu_Cau_May_Moc': 'Máy yêu cầu'
            }
        ).reset_index(drop=True)
        df_ro_view.insert(0, 'STT', range(1, len(df_ro_view) + 1))
        st.dataframe(df_ro_view, hide_index=True, use_container_width=True)
        st.caption(f"ℹ️ Quy tắc: Khám bệnh **{TG_KHAM}p** · Làm thủ thuật sau khám bệnh **{TG_SAU_KHAM}p** · Giãn cách chuyển lượt **{TG_BUFFER}p**. Đăng nhập **Admin** ở góc trên hoặc thanh bên để thay đổi thông số này.")

# ==========================================
# KHU VỰC 1: QUẢN LÝ NHÂN SỰ (MENU XỔ XUỐNG)
# ==========================================
with st.container(border=True, key="sec_block_01"):
    section_header("01", "CẬP NHẬT NHÂN SỰ LÀM VIỆC", f"{_n_bs} BS · {_n_ktv} KTV đang trực", "#0284C7", accent="blue")

    with st.expander(f"👥 Bấm để mở / thu gọn danh sách nhân sự làm việc ({_n_bs} BS · {_n_ktv} KTV đang trực)", expanded=False):
        tab_ns_list, tab_ns_manage = st.tabs(["📋 Bảng phân công nhân sự hôm nay", "⚙️ Thêm mới / Xóa nhân sự"])

        with tab_ns_list:
            ns_display = st.session_state.ns_data.copy()
            ns_display.insert(0, 'STT', range(1, len(ns_display) + 1))

            st.caption(f"⏱️ App xếp lịch trong khung **Giờ bắt đầu → Giờ tan ca** (bỏ qua giờ nghỉ trưa {LUNCH_START}–{LUNCH_END} trừ khi cài khung giờ nằm trong giờ trưa hoặc sau 17:00). "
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
            st.markdown("**➕ Thêm nhân viên mới**")
            col_n1, col_n2, col_n3 = st.columns([2, 1, 1])
            with col_n1: new_ten = st.text_input("Họ và Tên Nhân viên", key="new_staff_name")
            with col_n2: new_role = st.selectbox("Vai trò", ["Bác sĩ", "Kỹ thuật viên"], key="new_staff_role")
            with col_n3:
                st.write("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("Lưu nhân viên", type="primary"):
                    if new_ten.strip():
                        prefix = "bs" if new_role == "Bác sĩ" else "ktv"
                        new_ma = f"{prefix}-{new_ten.split()[-1]}{len(st.session_state.ns_data)}"
                        new_row = pd.DataFrame([{'Di_Lam': True, 'Ma_Nhan_Vien': new_ma, 'Ten_Nhan_Vien': new_ten, 'Ca_Lam_Viec': 'Cả ngày', 'Gio_Bat_Dau': CA_DEFAULTS['Cả ngày'][0], 'Gio_Tan_Ca': CA_DEFAULTS['Cả ngày'][1], 'Tang_Ca': False, 'Gio_Tang_Ca': '', 'Ghi_Chu': ''}])
                        st.session_state.ns_data = normalize_ns(pd.concat([st.session_state.ns_data, new_row], ignore_index=True))
                        st.session_state.ns_ver = st.session_state.get('ns_ver', 0) + 1
                        save_ns_data_db(st.session_state.ns_data, date_str)
                        st.rerun()

            st.divider()
            st.markdown("**🗑️ Xóa nhân viên**")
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
            st.warning(f"⚠️ {r['Ten_Nhan_Vien']}: Giờ tan ca ({r['Gio_Tan_Ca']}) phải sau Giờ bắt đầu ({r['Gio_Bat_Dau']}) — nhân viên này sẽ không được xếp lịch trong giờ.")
        if r['Tang_Ca'] and not parse_time_ranges(r['Gio_Tang_Ca']):
            st.warning(f"⚠️ {r['Ten_Nhan_Vien']}: Giờ tăng ca chưa hợp lệ (Vd đúng: {DEFAULT_OT}).")

    active_staff = st.session_state.ns_data[st.session_state.ns_data['Di_Lam'] == True]
    ktv_list = active_staff[active_staff['Ma_Nhan_Vien'].str.startswith('ktv-')]['Ma_Nhan_Vien'].tolist()
    bs_list = active_staff[active_staff['Ma_Nhan_Vien'].str.startswith('bs-')]['Ma_Nhan_Vien'].tolist()
    ten_nv_dict = dict(zip(st.session_state.ns_data['Ma_Nhan_Vien'], st.session_state.ns_data['Ten_Nhan_Vien']))

    if not ktv_list or not bs_list:
        st.warning("⚠️ Hệ thống cần ít nhất 1 BS và 1 KTV đánh dấu 'Đi làm' để tiếp tục.")
        st.stop()

# ==========================================
# KHU VỰC 2: QUẢN LÝ BỆNH NHÂN ĐANG ĐIỀU TRỊ
# ==========================================
st.session_state.bn_list = sanitize_bn_list(st.session_state.bn_list)
st.session_state.bn_list.sort(key=lambda x: x.get('Created_At', 0))
bs_all_codes = [c for c in st.session_state.ns_data['Ma_Nhan_Vien'] if str(c).startswith('bs-')]
is_weekend = selected_date.weekday() >= 5
KHAM_LABEL = f"🩺 Khám bệnh (xếp {TG_KHAM}p khám, làm thủ thuật sau {TG_SAU_KHAM}p)"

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
    if USE_GSHEETS:
        try:
            df_all = conn.read(worksheet="BenhNhan", ttl=0)
            if not df_all.empty and 'Date' in df_all.columns:
                for d, n in df_all.dropna(subset=['Date']).groupby('Date').size().items():
                    d = str(d)[:10]
                    if d != date_str and d not in result: result[d] = int(n)
        except: pass
    return dict(sorted(result.items(), reverse=True))

def load_bn_of_date(d):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(d)):
        return []
    p = f"bn_{d}.json"
    if os.path.exists(p):
        with open(p, 'r', encoding='utf-8') as fh: return sanitize_bn_list(json.load(fh))
    db = get_data_from_db("BenhNhan", d)
    return sanitize_bn_list(db.to_dict('records')) if db is not None else []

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

IMPORT_MODE_ADD = "➕ Thêm vào danh sách hiện tại"
IMPORT_MODE_REPLACE = "♻️ Thay thế toàn bộ danh sách hiện tại"

def do_import(df_sel, mode, skip_dup_name):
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
        if not ma: ma = gen_ma_bn(codes)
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
    msg = f"✅ Đã nhập {added} bệnh nhân vào ngày {selected_date.strftime('%d/%m/%Y')}."
    if dups: msg += f" Bỏ qua {len(dups)} BN đã có sẵn: {', '.join(dups)}."
    st.session_state.import_msg = msg

with st.container(border=True, key="sec_block_02"):
    section_header("02", "QUẢN LÝ BỆNH NHÂN ĐANG ĐIỀU TRỊ", f"{len(st.session_state.bn_list)} bệnh nhân", "#D97706", accent="amber")

    if 'import_msg' in st.session_state:
        st.success(st.session_state.pop('import_msg'))

    col_form, col_table = st.columns([1, 1.55])
    with col_form:
        st.markdown("#### ➕ Thêm Bệnh Nhân Mới")
        with st.container(border=True):
            with st.form("form_nhap_bn", clear_on_submit=True):
                ten_bn = st.text_input("Tên Bệnh Nhân (Bắt buộc)")

                col_b1, col_b2 = st.columns(2)
                with col_b1: gio_kham = st.text_input("Giờ khám (Nếu có)")
                with col_b2: gio_ra_vien = st.text_input("Giờ ra viện (Nếu có)")

                bs_kham = st.selectbox("Bác sĩ phụ trách", options=bs_list, format_func=lambda x: ten_nv_dict.get(x, x))
                kham_benh = st.checkbox(KHAM_LABEL, value=not is_weekend,
                                        help="Bỏ chọn nếu BN chỉ làm thủ thuật theo y lệnh đã có (VD: Thứ 7, Chủ nhật).")
                if is_weekend: st.caption(f"ℹ️ {WEEKDAY_VN[selected_date.weekday()]}: mặc định KHÔNG khám, chỉ làm thủ thuật theo y lệnh cũ.")
                y_lenh_chon = st.multiselect("Chỉ định Thủ thuật", options=danh_sach_thu_thuat)
                uu_tien_chon = st.multiselect("⭐ Thủ thuật ưu tiên (xếp trước, trong giờ hành chính)", options=danh_sach_thu_thuat,
                                              help="Thủ thuật ưu tiên chưa có trong 'Chỉ định Thủ thuật' sẽ được tự thêm vào y lệnh.")

                if st.form_submit_button("Lập Hồ Sơ", type="primary", use_container_width=True):
                    y_lenh_chon = y_lenh_chon + [t for t in uu_tien_chon if t not in y_lenh_chon]
                    if ten_bn.strip() == "": st.error("Vui lòng nhập tên Bệnh nhân!")
                    elif not y_lenh_chon: st.error("Vui lòng chọn ít nhất 1 thủ thuật!")
                    else:
                        ma_bn = gen_ma_bn({str(b['Ma_BN']) for b in st.session_state.bn_list})
                        st.session_state.bn_list.append({
                            "Ma_BN": ma_bn, "Ten_BN": ten_bn, "BS_Kham": bs_kham,
                            "Y_Lenh": ", ".join(y_lenh_chon), "Created_At": datetime.now().timestamp(),
                            "Gio_Ra_Vien": parse_time_input(gio_ra_vien),
                            "Gio_Kham": parse_time_input(gio_kham),
                            "Kham_Benh": bool(kham_benh),
                            "Uu_Tien": ", ".join(uu_tien_chon)
                        })
                        save_bn_data_db(st.session_state.bn_list, date_str)
                        st.success(f"Đã lập hồ sơ: {ten_bn} (Mã: {ma_bn})")
                        st.rerun()

    with col_table:
        st.markdown("#### 📋 Bệnh Nhân Đang Nằm Viện")
        with st.container(border=True):
            if len(st.session_state.bn_list) > 0:
                df_hienthi = pd.DataFrame(st.session_state.bn_list)
                if 'Uu_Tien' not in df_hienthi.columns: df_hienthi['Uu_Tien'] = ""
                df_hienthi['BS_Kham'] = df_hienthi['BS_Kham'].map(lambda x: ten_nv_dict.get(x, x))
                df_hienthi.insert(0, 'STT', range(1, len(df_hienthi) + 1))
                st.dataframe(df_hienthi[['STT', 'Ma_BN', 'Ten_BN', 'Kham_Benh', 'Gio_Kham', 'Gio_Ra_Vien', 'BS_Kham', 'Y_Lenh', 'Uu_Tien']].rename(columns={'Gio_Ra_Vien': 'Hẹn về', 'Gio_Kham': 'Giờ khám', 'Uu_Tien': '⭐ Ưu tiên'}),
                             column_config={"Kham_Benh": st.column_config.CheckboxColumn("Khám")},
                             hide_index=True, use_container_width=True, height=220)

                n_kham = sum(1 for b in st.session_state.bn_list if b.get('Kham_Benh', True))
                st.caption(f"🩺 Có khám: **{n_kham}** BN · Chỉ làm thủ thuật: **{len(st.session_state.bn_list) - n_kham}** BN")
                col_k1, col_k2, col_k3 = st.columns(3)
                if col_k1.button("🩺 Tất cả CÓ khám", use_container_width=True):
                    for b in st.session_state.bn_list: b['Kham_Benh'] = True
                    save_bn_data_db(st.session_state.bn_list, date_str)
                    st.rerun()
                if col_k2.button("🚫 Tất cả KHÔNG khám", use_container_width=True):
                    for b in st.session_state.bn_list: b['Kham_Benh'] = False
                    save_bn_data_db(st.session_state.bn_list, date_str)
                    st.rerun()
                buf_bn = io.BytesIO()
                with pd.ExcelWriter(buf_bn, engine='openpyxl') as writer: build_bn_export_df(st.session_state.bn_list).to_excel(writer, index=False, sheet_name='Danh_Sach_BN')
                col_k3.download_button("📤 Xuất DS BN", data=buf_bn.getvalue(), file_name=f"DanhSach_BN_{selected_date.strftime('%d%m%Y')}.xlsx", use_container_width=True)

                with st.expander("✏️ Điều chỉnh Y Lệnh, Ưu tiên hoặc Cho Ra Viện"):
                    _bn_labels = [f"{b['Ma_BN']} - {b['Ten_BN']}" for b in st.session_state.bn_list]
                    edit_idx = st.selectbox("🔍 Chọn Bệnh nhân:", options=range(len(_bn_labels)), format_func=lambda i, lbls=_bn_labels: lbls[i])
                    selected_bn = st.session_state.bn_list[edit_idx]
                    current_yl = [t.strip() for t in selected_bn['Y_Lenh'].split(",") if t.strip() in danh_sach_thu_thuat]

                    col_e1, col_e2 = st.columns(2)
                    with col_e1:
                        edit_ten = st.text_input("Sửa Tên BN:", value=selected_bn['Ten_BN'])
                        edit_bs = st.selectbox("Đổi BS phụ trách:", options=bs_list, format_func=lambda x: ten_nv_dict.get(x, x), index=bs_list.index(selected_bn['BS_Kham']) if selected_bn['BS_Kham'] in bs_list else 0)
                    with col_e2:
                        edit_gk = st.text_input("Giờ khám mới:", value=selected_bn.get('Gio_Kham', ''))
                        edit_rv = st.text_input("Giờ ra viện mới:", value=selected_bn.get('Gio_Ra_Vien', ''))

                    edit_kb = st.checkbox(KHAM_LABEL, value=selected_bn.get('Kham_Benh', True), key=f"edit_kb_{selected_bn['Ma_BN']}")
                    edit_yl = st.multiselect("Thêm/Bớt Thủ thuật:", options=danh_sach_thu_thuat, default=current_yl)
                    cur_ut = get_uu_tien(selected_bn)
                    edit_ut = st.multiselect("⭐ Thủ thuật ưu tiên (xếp trước, trong giờ hành chính):", options=edit_yl,
                                             default=[t for t in edit_yl if t in cur_ut], key=f"edit_ut_{selected_bn['Ma_BN']}_{abs(hash(tuple(edit_yl)))}")

                    col_btn1, col_btn2 = st.columns(2)
                    if col_btn1.button("💾 Cập nhật", type="primary", use_container_width=True):
                        st.session_state.bn_list[edit_idx]['Ten_BN'] = edit_ten
                        st.session_state.bn_list[edit_idx]['BS_Kham'] = edit_bs
                        st.session_state.bn_list[edit_idx]['Y_Lenh'] = ", ".join(edit_yl)
                        st.session_state.bn_list[edit_idx]['Uu_Tien'] = ", ".join(t for t in edit_ut if t in edit_yl)
                        st.session_state.bn_list[edit_idx]['Gio_Kham'] = parse_time_input(edit_gk)
                        st.session_state.bn_list[edit_idx]['Gio_Ra_Vien'] = parse_time_input(edit_rv)
                        st.session_state.bn_list[edit_idx]['Kham_Benh'] = bool(edit_kb)
                        save_bn_data_db(st.session_state.bn_list, date_str)
                        st.rerun()
                    if col_btn2.button("🏥 Ra viện", type="secondary", use_container_width=True):
                        st.session_state.bn_list.pop(edit_idx)
                        save_bn_data_db(st.session_state.bn_list, date_str)
                        st.rerun()
            else:
                st.info("Khoa hiện không có bệnh nhân.")

    if st.toggle("📥 Nhập danh sách bệnh nhân từ ngày khác / file Excel", key="import_open"):
        with st.container(border=True):
            src = st.radio("Nguồn dữ liệu:", ["📅 Chọn từ ngày đã lưu trong app", "📄 Từ file Excel"], horizontal=True, key="import_src")
            keep_times = st.checkbox("Giữ lại Giờ khám / Giờ ra viện của ngày cũ", value=False, key="import_keep_times")
            raw_list, src_key, warns = [], None, []

            if src.startswith("📅"):
                saved = list_saved_bn_dates()
                if not saved:
                    st.info("Chưa có ngày nào được lưu (app giữ dữ liệu trong 1 tháng / 30 ngày gần nhất). Hãy dùng tuỳ chọn 'Từ file Excel'.")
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
                        if fmt: st.caption(f"📄 Nhận dạng file: **{fmt}**")
                        else: st.error("Không tìm thấy cột 'Tên Bệnh Nhân' và 'Thủ thuật' trong file.")
                    except Exception as e:
                        st.error(f"Không đọc được file Excel: {e}")
                    src_key = f"f{up.name}_{up.size}"

            if raw_list:
                df_cand, warns = build_import_candidates(raw_list, keep_times)
                if warns:
                    with st.expander(f"⚠️ {len(warns)} cảnh báo khi đọc dữ liệu"):
                        for w in warns: st.markdown(f"- {w}")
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
                        "Uu_Tien": st.column_config.TextColumn("⭐ Ưu tiên", disabled=True),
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
                    st.button(f"✅ Nhập {len(df_sel)} BN đã chọn", type="primary", use_container_width=True,
                              disabled=len(df_sel) == 0, on_click=do_import, args=(df_sel, mode, skip_dup))

# ==========================================
# KHU VỰC 3: THUẬT TOÁN QUÉT KHE THỜI GIAN & KẾT QUẢ
# ==========================================
def get_conflict_end(intervals, start, end):
    for (s, e) in intervals:
        if start < e and end > s: return e
    return None

def to_dt(hhmm):
    return datetime.strptime(f"{date_str} {hhmm}", "%Y-%m-%d %H:%M")

def merge_intervals(ivs):
    out = []
    for a, b in sorted(ivs):
        if out and a <= out[-1][1]: out[-1] = (out[-1][0], max(out[-1][1], b))
        else: out.append((a, b))
    return out

def intersect_intervals(A, B):
    return merge_intervals([(max(a1, a2), min(b1, b2)) for a1, b1 in A for a2, b2 in B if max(a1, a2) < min(b1, b2)])

def next_fit(ivs, t, dur):
    for a, b in ivs:
        cand = max(t, a)
        if cand + dur <= b: return cand
    return None

def inside(ivs, s, e):
    return any(a <= s and e <= b for a, b in ivs)

def fmt_ivs(ivs):
    return ", ".join(f"{a:%H:%M}-{b:%H:%M}" for a, b in ivs) or "chưa cài đặt"

def build_staff_windows(staff_df):
    lunch_s, lunch_e = to_dt(LUNCH_START), to_dt(LUNCH_END)
    hc = [(to_dt(a), to_dt(b)) for a, b in HC_RANGES]
    reg, ot_only, has_ot = {}, {}, set()
    for _, row in staff_df.iterrows():
        nv = row['Ma_Nhan_Vien']
        d_s, d_e = CA_DEFAULTS.get(row.get('Ca_Lam_Viec', 'Cả ngày'), CA_DEFAULTS['Cả ngày'])
        s_dt = to_dt(parse_time_input(row.get('Gio_Bat_Dau', '')) or d_s)
        e_dt = to_dt(parse_time_input(row.get('Gio_Tan_Ca', '')) or d_e)
        if e_dt <= s_dt: reg[nv] = []
        elif s_dt < lunch_s and e_dt > lunch_e: reg[nv] = [(s_dt, lunch_s), (lunch_e, e_dt)]
        else: reg[nv] = [(s_dt, e_dt)]
        ot_only[nv] = []
        if to_bool(row.get('Tang_Ca', False), False):
            ot_only[nv] = merge_intervals([(to_dt(a), to_dt(b)) for a, b in parse_time_ranges(row.get('Gio_Tang_Ca', '') or DEFAULT_OT)])
            if ot_only[nv]: has_ot.add(nv)
    allowed_reg = reg
    allowed_ot = {nv: merge_intervals(reg[nv] + ot_only[nv]) for nv in reg}
    allowed_hc = {nv: intersect_intervals(reg[nv], hc) for nv in reg}
    return allowed_reg, allowed_ot, allowed_hc, has_ot

with st.container(border=True, key="sec_block_03"):
    section_header("03", "XẾP LỊCH", f"Khám {TG_KHAM}p · Chờ sau khám {TG_SAU_KHAM}p · Xếp cuối: {', '.join(sorted(tt_last_set)) or 'Không'}", "#059669", accent="emerald")

    if st.button("🚀 TIẾN HÀNH XẾP LỊCH", type="primary", use_container_width=True):
        if len(st.session_state.bn_list) == 0:
            st.warning("⚠️ Vui lòng thêm ít nhất 1 bệnh nhân trước khi xếp lịch.")
        else:
            limit_end_of_day = datetime.strptime(f"{date_str} 23:59:00", "%Y-%m-%d %H:%M:%S")
            d_buffer = timedelta(minutes=TG_BUFFER)
            d_sau_kham = timedelta(minutes=TG_SAU_KHAM)

            st.session_state.unscheduled_logs = []
            unscheduled_logs = []
            schedule_records = []
            ten_bn_dict = {bn['Ma_BN']: bn['Ten_BN'] for bn in st.session_state.bn_list}
            bn_map = {bn['Ma_BN']: bn for bn in st.session_state.bn_list}
            uu_tien_dict = {bn['Ma_BN']: get_uu_tien(bn) for bn in st.session_state.bn_list}

            actual_bs_dict = {}
            for bn in st.session_state.bn_list:
                bs = bn['BS_Kham']
                if bs not in bs_list: bs = bs_list[0]
                actual_bs_dict[bn['Ma_BN']] = bs

            all_bn = [bn['Ma_BN'] for bn in st.session_state.bn_list]
            patient_busy = {bn: [] for bn in all_bn}
            patient_ready = {}
            staff_active_busy = {s: [] for s in (bs_list + ktv_list)}
            staff_load = {}
            staff_task_count = {}

            cur_may_caps = {str(r_m['Ten_May']).strip(): max(0, int(r_m['So_Luong'])) for _, r_m in st.session_state.may_data.iterrows()}
            cur_config_sig = compute_sched_sig(st.session_state.may_data)
            prev_config_sig = st.session_state.get('sched_config_sig')
            config_changed = (prev_config_sig is not None and cur_config_sig != prev_config_sig)

            machine_capacities = {**MACHINE_DEFAULTS, **cur_may_caps, 'Không': 100, 'Không dùng máy': 100}
            machine_busy = {}
            for _, row in df_thongso.iterrows():
                may = clean_str(row['Yeu_Cau_May_Moc']) or 'Không'
                cap = max(0, int(machine_capacities.get(may, 1)))
                if may not in machine_busy: machine_busy[may] = {i: [] for i in range(cap)}
            if 'Không' not in machine_busy: machine_busy['Không'] = {0: []}

            allowed_reg, allowed_ot, allowed_hc, staff_has_ot = build_staff_windows(active_staff)
            all_starts = [ivs[0][0] for ivs in allowed_ot.values() if ivs]
            day_start = min(all_starts) if all_starts else to_dt(CA_DEFAULTS["Cả ngày"][0])

            def is_ot(nv, s, e):
                return nv in staff_has_ot and not inside(allowed_reg.get(nv, []), s, e)

            def find_slot(t, ma_bn, thao_tac, cho, may_moc, staff_cands, allowed):
                d_active, d_total = timedelta(minutes=thao_tac), timedelta(minutes=thao_tac + cho)
                while t < limit_end_of_day:
                    end_active, end_total = t + d_active, t + d_total
                    c_p = get_conflict_end(patient_busy[ma_bn], t, end_total + d_buffer)
                    if c_p: t = c_p; continue
                    m_idx = None
                    if may_moc is not None:
                        if not machine_busy.get(may_moc): return None
                        min_m_c = limit_end_of_day
                        for idx, m_intervals in machine_busy[may_moc].items():
                            c_e = get_conflict_end(m_intervals, t, end_total)
                            if not c_e: m_idx = idx; break
                            if c_e < min_m_c: min_m_c = c_e
                        if m_idx is None: t = min_m_c; continue
                    staff_assigned, next_t = None, limit_end_of_day
                    for s in staff_cands:
                        nf = next_fit(allowed.get(s, []), t, d_total)
                        if nf is None: continue
                        if nf > t: next_t = min(next_t, nf); continue
                        c_e = get_conflict_end(staff_active_busy[s], t, end_active + d_buffer)
                        if c_e: next_t = min(next_t, c_e); continue
                        if staff_assigned is None or (staff_load.get(s, 0), staff_task_count.get(s, 0)) < (staff_load.get(staff_assigned, 0), staff_task_count.get(staff_assigned, 0)):
                            staff_assigned = s
                    if staff_assigned is not None: return t, staff_assigned, m_idx
                    if next_t >= limit_end_of_day: return None
                    t = next_t
                return None

            # ================== XÁC ĐỊNH LỊCH BASELINE ==================
            df_baseline = None
            if 'df_schedule' in st.session_state and isinstance(st.session_state.df_schedule, pd.DataFrame) and not st.session_state.df_schedule.empty:
                df_baseline = st.session_state.df_schedule.copy()
            elif os.path.exists(f"sched_{date_str}.json"):
                try: df_baseline = pd.read_json(f"sched_{date_str}.json", orient='records')
                except: pass
            if df_baseline is None or df_baseline.empty:
                fb_sched = get_fallback_file('sched', 'json', selected_date)
                if fb_sched:
                    try: df_baseline = pd.read_json(fb_sched, orient='records')
                    except: pass

            if df_baseline is not None and not df_baseline.empty:
                df_baseline['Start'] = pd.to_datetime(df_baseline['Start']).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                df_baseline['Finish'] = pd.to_datetime(df_baseline['Finish']).apply(lambda dt: datetime.combine(selected_date, dt.time()))
                if 'Base_Task' in df_baseline.columns:
                    df_baseline['Base_Task'] = df_baseline['Base_Task'].apply(
                        lambda b: "Khám bệnh" if clean_str(b) == "Khám bệnh" else canonicalize_tt_name(b)
                    )
                if 'Task' in df_baseline.columns:
                    def _norm_task_col(t):
                        ts = clean_str(t)
                        if ts == "Khám bệnh": return ts
                        if ts.endswith(" - Lưu"): return f"{canonicalize_tt_name(ts[:-6])} - Lưu"
                        return canonicalize_tt_name(ts)
                    df_baseline['Task'] = df_baseline['Task'].apply(_norm_task_col)

            baseline_bns = set(df_baseline['Ma_BN'].unique()) if (df_baseline is not None and not df_baseline.empty) else set()
            new_bns = set(all_bn) - baseline_bns
            old_bns = set(all_bn) & baseline_bns

            scheduled_khambenh = set()
            scheduled_thuthuat = []
            bn_last_finish = {}
            bn_nonlast_finish = {}
            tt_dict = df_thongso.set_index('Ma_Thu_Thuat').to_dict('index')

            # BƯỚC 1: KHÔI PHỤC VÀ GIỮ NGUYÊN GIỜ LÀM CỦA BN CŨ (KHI VẪN HỢP LỆ THEO QUY TẮC MỚI)
            keep_pairs = {}
            temp_m_busy = {m: {i: [] for i in slots} for m, slots in machine_busy.items()}
            kept_kham_end = {}
            kept_nonlast_end = {}

            if df_baseline is not None and not df_baseline.empty:
                exec_rows = df_baseline[df_baseline.get('Loai_Thoi_Gian', 'Thực hiện') == "Thực hiện"] if 'Loai_Thoi_Gian' in df_baseline.columns else df_baseline

                # Pass 1: Khám bệnh
                for _, row in exec_rows.iterrows():
                    if row.get('Base_Task') != "Khám bệnh": continue
                    ma_bn = row['Ma_BN']
                    if ma_bn not in old_bns: continue
                    bn_obj = bn_map.get(ma_bn)
                    if not bn_obj or not bn_obj.get('Kham_Benh', True): continue
                    nv_clean = str(row['Nhan_Vien']).replace(" (Theo dõi)", "")
                    if nv_clean not in staff_active_busy: continue
                    t_start, t_finish = row['Start'], row['Finish']
                    if int(round((t_finish - t_start).total_seconds() / 60)) != TG_KHAM: continue
                    if not inside(allowed_ot.get(nv_clean, []), t_start, t_finish): continue
                    keep_pairs[(ma_bn, "Khám bệnh")] = is_ot(nv_clean, t_start, t_finish)
                    kept_kham_end[ma_bn] = t_finish

                # Pass 2: Thủ thuật thường (không phải Xep_Cuoi)
                if not config_changed:
                    for _, row in exec_rows.iterrows():
                        b_task = row.get('Base_Task')
                        if b_task == "Khám bệnh" or b_task in tt_last_set: continue
                        ma_bn = row['Ma_BN']
                        if ma_bn not in old_bns: continue
                        bn_obj = bn_map.get(ma_bn)
                        if not bn_obj: continue
                        nv_clean = str(row['Nhan_Vien']).replace(" (Theo dõi)", "")
                        if nv_clean not in staff_active_busy: continue
                        y_lenh_list = [t.strip() for t in bn_obj['Y_Lenh'].split(",") if t.strip()]
                        if b_task not in y_lenh_list: continue
                        tt_info = tt_dict.get(ma_thu_thuat_dict.get(b_task))
                        if not tt_info: continue
                        t_start = row['Start']
                        t_end = t_start + timedelta(minutes=int(tt_info['Thoi_Gian_Thao_Tac_Phut']) + int(tt_info['Thoi_Gian_Cho_Phut']))
                        if ma_bn in kept_kham_end and t_start < kept_kham_end[ma_bn] + d_sau_kham: continue
                        allowed = allowed_hc if b_task in uu_tien_dict.get(ma_bn, set()) else allowed_ot
                        if not inside(allowed.get(nv_clean, []), t_start, t_end): continue
                        may_chk = clean_str(tt_info['Yeu_Cau_May_Moc']) or 'Không'
                        if may_chk not in temp_m_busy: may_chk = 'Không'
                        m_ok = False
                        for _, m_ivs in temp_m_busy[may_chk].items():
                            if not get_conflict_end(m_ivs, t_start, t_end):
                                m_ivs.append((t_start, t_end))
                                m_ok = True
                                break
                        if not m_ok: continue
                        keep_pairs[(ma_bn, b_task)] = is_ot(nv_clean, t_start, t_end)
                        kept_nonlast_end[ma_bn] = max(kept_nonlast_end.get(ma_bn, datetime.min), t_end)

                    # Pass 3: Thủ thuật Xep_Cuoi
                    bns_with_unkept_nonlast = set()
                    for bn_obj in st.session_state.bn_list:
                        m_id = bn_obj['Ma_BN']
                        if m_id not in old_bns: continue
                        for t_name in [t.strip() for t in bn_obj['Y_Lenh'].split(",") if t.strip()]:
                            if t_name not in tt_last_set and (m_id, t_name) not in keep_pairs:
                                bns_with_unkept_nonlast.add(m_id)

                    for _, row in exec_rows.iterrows():
                        b_task = row.get('Base_Task')
                        if b_task not in tt_last_set: continue
                        ma_bn = row['Ma_BN']
                        if ma_bn not in old_bns or ma_bn in bns_with_unkept_nonlast: continue
                        bn_obj = bn_map.get(ma_bn)
                        if not bn_obj: continue
                        nv_clean = str(row['Nhan_Vien']).replace(" (Theo dõi)", "")
                        if nv_clean not in staff_active_busy: continue
                        y_lenh_list = [t.strip() for t in bn_obj['Y_Lenh'].split(",") if t.strip()]
                        if b_task not in y_lenh_list: continue
                        tt_info = tt_dict.get(ma_thu_thuat_dict.get(b_task))
                        if not tt_info: continue
                        t_start = row['Start']
                        t_end = t_start + timedelta(minutes=int(tt_info['Thoi_Gian_Thao_Tac_Phut']) + int(tt_info['Thoi_Gian_Cho_Phut']))
                        if ma_bn in kept_kham_end and t_start < kept_kham_end[ma_bn] + d_sau_kham: continue
                        if ma_bn in kept_nonlast_end and t_start < kept_nonlast_end[ma_bn] + d_buffer: continue
                        allowed = allowed_hc if b_task in uu_tien_dict.get(ma_bn, set()) else allowed_ot
                        if not inside(allowed.get(nv_clean, []), t_start, t_end): continue
                        may_chk = clean_str(tt_info['Yeu_Cau_May_Moc']) or 'Không'
                        if may_chk not in temp_m_busy: may_chk = 'Không'
                        m_ok = False
                        for _, m_ivs in temp_m_busy[may_chk].items():
                            if not get_conflict_end(m_ivs, t_start, t_end):
                                m_ivs.append((t_start, t_end))
                                m_ok = True
                                break
                        if not m_ok: continue
                        keep_pairs[(ma_bn, b_task)] = is_ot(nv_clean, t_start, t_end)

            # 1B. Khôi phục các mục được giữ
            restored_m_idx = {}
            if df_baseline is not None and not df_baseline.empty:
                for _, row in df_baseline.iterrows():
                    ma_bn = row['Ma_BN']
                    b_task = row['Base_Task']
                    if (ma_bn, b_task) not in keep_pairs: continue
                    t_start = row['Start']
                    t_finish = row['Finish']
                    nv = row['Nhan_Vien']
                    l_tg = row.get('Loai_Thoi_Gian', 'Thực hiện')

                    if b_task == "Khám bệnh":
                        if l_tg == "Thực hiện":
                            scheduled_khambenh.add(ma_bn)
                            patient_ready[ma_bn] = max(patient_ready.get(ma_bn, datetime.min), t_finish + d_sau_kham)
                            patient_busy[ma_bn].append((t_start, t_finish + d_sau_kham))
                            if nv in staff_active_busy: staff_active_busy[nv].append((t_start, t_finish + d_buffer))
                    else:
                        if l_tg == "Thực hiện":
                            scheduled_thuthuat.append((ma_bn, b_task))
                            tt_info = tt_dict.get(ma_thu_thuat_dict.get(b_task))
                            if tt_info:
                                thao_tac = int(tt_info['Thoi_Gian_Thao_Tac_Phut'])
                                cho = int(tt_info['Thoi_Gian_Cho_Phut'])
                                end_active = t_start + timedelta(minutes=thao_tac)
                                end_total = t_start + timedelta(minutes=thao_tac + cho)
                                t_finish = end_active

                                patient_busy[ma_bn].append((t_start, end_total + d_buffer))
                                bn_last_finish[ma_bn] = max(bn_last_finish.get(ma_bn, datetime.min), end_total)
                                if b_task not in tt_last_set:
                                    bn_nonlast_finish[ma_bn] = max(bn_nonlast_finish.get(ma_bn, datetime.min), end_total)
                                if nv in staff_active_busy: staff_active_busy[nv].append((t_start, end_active + d_buffer))
                                staff_load[nv] = staff_load.get(nv, 0) + thao_tac
                                staff_task_count[nv] = staff_task_count.get(nv, 0) + 1

                                may_moc = clean_str(tt_info['Yeu_Cau_May_Moc']) or 'Không'
                                if may_moc not in machine_busy: may_moc = 'Không'
                                for idx, m_intervals in machine_busy[may_moc].items():
                                    if not get_conflict_end(m_intervals, t_start, end_total):
                                        m_intervals.append((t_start, end_total))
                                        if is_hong_ngoai_job(may_moc, b_task):
                                            restored_m_idx[(ma_bn, b_task)] = idx
                                        break

                    r_dict = row.to_dict()
                    r_dict['Start'] = t_start
                    r_dict['Finish'] = t_finish
                    r_dict['Thay_Doi'] = ""
                    r_dict['Gio_Cu'] = ""
                    r_dict['Tang_Ca'] = "⏰ Tăng ca" if keep_pairs[(ma_bn, b_task)] else ""
                    r_dict['Uu_Tien'] = "⭐ Ưu tiên" if b_task in uu_tien_dict.get(ma_bn, set()) else ""
                    schedule_records.append(r_dict)

                if restored_m_idx:
                    for rec in schedule_records:
                        key_hm = (rec.get('Ma_BN'), rec.get('Base_Task'))
                        if key_hm in restored_m_idx:
                            m_num = restored_m_idx[key_hm] + 1
                            rec['Task'] = f"Hồng ngoại {m_num} - Lưu" if rec.get('Loai_Thoi_Gian') == "Theo dõi" else f"Hồng ngoại {m_num}"

            # BƯỚC 2: XẾP LỊCH KHÁM BỆNH CHO CÁC CA CHƯA CÓ LỊCH KHÁM
            bns_fixed = []
            bns_auto = []
            for bn in st.session_state.bn_list:
                if bn['Ma_BN'] in scheduled_khambenh:
                    continue
                gk_str = str(bn.get('Gio_Kham', '')).strip()
                if not bn.get('Kham_Benh', True):
                    if gk_str and gk_str.lower() not in ['nan', 'none']:
                        try: patient_ready[bn['Ma_BN']] = datetime.strptime(f"{date_str} {gk_str}", "%Y-%m-%d %H:%M")
                        except: pass
                    continue
                if gk_str and gk_str.lower() not in ['nan', 'none']:
                    try:
                        start_t = datetime.strptime(f"{date_str} {gk_str}", "%Y-%m-%d %H:%M")
                        bns_fixed.append((bn, start_t))
                    except: bns_auto.append(bn)
                else: bns_auto.append(bn)

            def schedule_kham_for_bn(bn, earliest_t):
                ma_bn = bn['Ma_BN']
                bs = actual_bs_dict[ma_bn]
                res = find_slot(earliest_t, ma_bn, TG_KHAM, 0, None, [bs], allowed_reg)
                if res is None and bs in staff_has_ot:
                    res = find_slot(earliest_t, ma_bn, TG_KHAM, 0, None, [bs], allowed_ot)
                if res:
                    t, _, _ = res
                    end_t = t + timedelta(minutes=TG_KHAM)
                    patient_busy[ma_bn].append((t, end_t + d_sau_kham))
                    staff_active_busy[bs].append((t, end_t + d_buffer))
                    patient_ready[ma_bn] = end_t + d_sau_kham
                    schedule_records.append(dict(
                        Task="Khám bệnh", Base_Task="Khám bệnh", Loai_Thoi_Gian="Thực hiện",
                        Ma_BN=ma_bn, Ten_BN=ten_bn_dict[ma_bn], Nhan_Vien=bs,
                        Ten_NV_Full=ten_nv_dict.get(bs, bs), Start=t, Finish=end_t,
                        Thay_Doi="Mới" if ma_bn in new_bns else "Đổi giờ", Gio_Cu="",
                        Tang_Ca="⏰ Tăng ca" if is_ot(bs, t, end_t) else "", Uu_Tien=""
                    ))
                else:
                    khung_bs = fmt_ivs(allowed_ot.get(bs, []))
                    unscheduled_logs.append(f"❌ **{ten_bn_dict[ma_bn]}**: Không kịp xếp 'Khám bệnh' trong khung giờ làm việc ({khung_bs}) của Bác sĩ {ten_nv_dict.get(bs, bs)}. Yêu cầu kéo dài thời gian làm (chỉnh Giờ tan ca / bật Tăng ca) hoặc điều chỉnh thêm nhân viên.")
                    patient_ready[ma_bn] = limit_end_of_day

            bns_fixed.sort(key=lambda x: x[1])
            for bn, start_t in bns_fixed:
                schedule_kham_for_bn(bn, start_t)

            bns_auto.sort(key=lambda x: (0 if uu_tien_dict.get(x['Ma_BN']) else 1, 0 if x['Ma_BN'] in new_bns else 1, x.get('Created_At', 0)))
            for bn in bns_auto:
                bs = actual_bs_dict[bn['Ma_BN']]
                start_bs = allowed_ot[bs][0][0] if allowed_ot.get(bs) else day_start
                schedule_kham_for_bn(bn, start_bs)

            # BƯỚC 3: TẬP HỢP CÁC JOBS THỦ THUẬT CẦN XẾP
            jobs = []
            for bn in st.session_state.bn_list:
                ma_bn = bn['Ma_BN']
                if patient_ready.get(ma_bn) == limit_end_of_day:
                    continue

                rv_str = str(bn.get('Gio_Ra_Vien', '')).strip()
                discharge_dt = limit_end_of_day
                if rv_str and rv_str.lower() not in ['nan', 'none']:
                    try: discharge_dt = datetime.strptime(f"{date_str} {rv_str}", "%Y-%m-%d %H:%M")
                    except: pass

                is_new_bn = (ma_bn in new_bns)
                bn_ut = uu_tien_dict.get(ma_bn, set())
                for tt in [t.strip() for t in bn['Y_Lenh'].split(",") if t.strip()]:
                    if tt not in ma_thu_thuat_dict:
                        continue
                    if (ma_bn, tt) in scheduled_thuthuat:
                        scheduled_thuthuat.remove((ma_bn, tt))
                        continue

                    is_prio = (tt in bn_ut)
                    is_last = (tt in tt_last_set)
                    old_rows = pd.DataFrame()
                    if df_baseline is not None and not df_baseline.empty:
                        old_rows = df_baseline[(df_baseline['Ma_BN'] == ma_bn) & (df_baseline['Base_Task'] == tt)]

                    if is_new_bn:
                        thay_doi = "Mới"
                        gio_cu = ""
                        earliest_t = max(day_start, patient_ready.get(ma_bn, day_start))
                    elif not old_rows.empty:
                        thay_doi = "Đổi giờ"
                        gio_cu = old_rows.iloc[0]['Start'].strftime("%H:%M")
                        earliest_t = max(day_start, patient_ready.get(ma_bn, day_start))
                    else:
                        thay_doi = "Mới"
                        gio_cu = ""
                        if is_prio:
                            earliest_t = max(day_start, patient_ready.get(ma_bn, day_start))
                        else:
                            earliest_t = max(day_start, bn_last_finish.get(ma_bn, day_start), patient_ready.get(ma_bn, day_start))

                    jobs.append({
                        'Ma_BN': ma_bn, 'Ma_Thu_Thuat': ma_thu_thuat_dict[tt], 'Ten_Thu_Thuat': tt,
                        'Discharge_Time': discharge_dt, 'Created_At': bn.get('Created_At', 0),
                        'Is_New_BN': is_new_bn, 'Is_Priority': is_prio, 'Is_Last': is_last,
                        'Earliest_T': earliest_t, 'Thay_Doi': thay_doi, 'Gio_Cu': gio_cu
                    })

            def commit_job(job, best_start, best_staff, best_machine_idx):
                ma_bn = job['Ma_BN']
                tt_info = tt_dict[job['Ma_Thu_Thuat']]
                thao_tac = int(tt_info['Thoi_Gian_Thao_Tac_Phut'])
                cho = int(tt_info['Thoi_Gian_Cho_Phut'])
                may_moc = clean_str(tt_info['Yeu_Cau_May_Moc']) or 'Không'
                if may_moc not in machine_busy: may_moc = 'Không'

                end_active = best_start + timedelta(minutes=thao_tac)
                end_total = best_start + timedelta(minutes=thao_tac + cho)
                tc_flag = "⏰ Tăng ca" if is_ot(best_staff, best_start, end_total) else ""
                ut_flag = "⭐ Ưu tiên" if job.get('Is_Priority') else ""
                same_old_time = (job['Thay_Doi'] == "Đổi giờ" and job.get('Gio_Cu') and best_start.strftime("%H:%M") == job['Gio_Cu'])
                td_val = "" if same_old_time else job['Thay_Doi']
                gc_val = "" if same_old_time else job['Gio_Cu']

                task_display = job['Ten_Thu_Thuat']
                if is_hong_ngoai_job(may_moc, task_display):
                    m_num = (best_machine_idx if best_machine_idx is not None else 0) + 1
                    task_display = f"Hồng ngoại {m_num}"

                schedule_records.append(dict(
                    Task=task_display, Base_Task=job['Ten_Thu_Thuat'], Loai_Thoi_Gian="Thực hiện",
                    Ma_BN=ma_bn, Ten_BN=ten_bn_dict[ma_bn], Nhan_Vien=best_staff,
                    Ten_NV_Full=ten_nv_dict.get(best_staff, best_staff), Start=best_start, Finish=end_active,
                    Thay_Doi=td_val, Gio_Cu=gc_val, Tang_Ca=tc_flag, Uu_Tien=ut_flag
                ))
                if cho > 0:
                    schedule_records.append(dict(
                        Task=f"{task_display} - Lưu", Base_Task=job['Ten_Thu_Thuat'], Loai_Thoi_Gian="Theo dõi",
                        Ma_BN=ma_bn, Ten_BN=ten_bn_dict[ma_bn], Nhan_Vien=f"{best_staff} (Theo dõi)",
                        Ten_NV_Full=f"{ten_nv_dict.get(best_staff, best_staff)} (Theo dõi)", Start=end_active, Finish=end_total,
                        Thay_Doi=td_val, Gio_Cu=gc_val, Tang_Ca=tc_flag, Uu_Tien=ut_flag
                    ))

                patient_busy[ma_bn].append((best_start, end_total + d_buffer))
                staff_active_busy[best_staff].append((best_start, end_active + d_buffer))
                staff_load[best_staff] = staff_load.get(best_staff, 0) + thao_tac
                staff_task_count[best_staff] = staff_task_count.get(best_staff, 0) + 1
                machine_busy[may_moc][best_machine_idx].append((best_start, end_total))
                bn_last_finish[ma_bn] = max(bn_last_finish.get(ma_bn, datetime.min), end_total)
                if not job.get('Is_Last'):
                    bn_nonlast_finish[ma_bn] = max(bn_nonlast_finish.get(ma_bn, datetime.min), end_total)

            def sweep_jobs(job_list, allowed_map, restrict_staff=None):
                remaining = list(job_list)
                unscheduled = []
                while remaining:
                    best_job_idx = -1
                    best_start = limit_end_of_day
                    best_staff = None
                    best_machine_idx = None

                    for i, job in enumerate(remaining):
                        ma_bn = job['Ma_BN']
                        tt_info = tt_dict[job['Ma_Thu_Thuat']]
                        thao_tac = int(tt_info['Thoi_Gian_Thao_Tac_Phut'])
                        cho = int(tt_info['Thoi_Gian_Cho_Phut'])
                        may_moc = clean_str(tt_info['Yeu_Cau_May_Moc']) or 'Không'
                        if may_moc not in machine_busy: may_moc = 'Không'

                        actual_bs = actual_bs_dict[ma_bn]
                        potential_staff = [actual_bs] if tt_info['Nguoi_Phu_Trach'] == 'BS' else ktv_list
                        if restrict_staff is not None:
                            potential_staff = [s for s in potential_staff if s in restrict_staff]
                        if not potential_staff:
                            continue

                        res = find_slot(job['Earliest_T'], ma_bn, thao_tac, cho, may_moc, potential_staff, allowed_map)
                        if res is None:
                            continue
                        job_best_t, job_best_s, job_best_m = res
                        if job_best_t < best_start:
                            best_start, best_job_idx, best_staff, best_machine_idx = job_best_t, i, job_best_s, job_best_m
                        elif job_best_t == best_start and job_best_t != limit_end_of_day:
                            if job['Is_New_BN'] and not remaining[best_job_idx]['Is_New_BN']:
                                best_start, best_job_idx, best_staff, best_machine_idx = job_best_t, i, job_best_s, job_best_m
                            elif job['Discharge_Time'] < remaining[best_job_idx]['Discharge_Time']:
                                best_start, best_job_idx, best_staff, best_machine_idx = job_best_t, i, job_best_s, job_best_m

                    if best_job_idx == -1:
                        unscheduled.extend(remaining)
                        break
                    job = remaining.pop(best_job_idx)
                    commit_job(job, best_start, best_staff, best_machine_idx)
                return unscheduled

            def append_unsched_log(job, is_hc_only=False):
                tt_info = tt_dict[job['Ma_Thu_Thuat']]
                if tt_info['Nguoi_Phu_Trach'] == 'BS':
                    req_s = actual_bs_dict[job['Ma_BN']]
                    if is_hc_only:
                        nv_desc = f"Bác sĩ {ten_nv_dict.get(req_s, req_s)} (giờ hành chính: {fmt_ivs(allowed_hc.get(req_s, []))})"
                    else:
                        nv_desc = f"Bác sĩ {ten_nv_dict.get(req_s, req_s)} (khung giờ: {fmt_ivs(allowed_ot.get(req_s, []))})"
                else:
                    nv_desc = "đội ngũ KTV trong khung giờ hành chính" if is_hc_only else "đội ngũ KTV (đã hết khung giờ làm việc / giờ tăng ca)"

                may_req = clean_str(tt_info['Yeu_Cau_May_Moc'])
                if may_req not in ('', 'Không', 'Không dùng máy') and machine_capacities.get(may_req, 1) <= 0:
                    if is_hc_only:
                        unscheduled_logs.append(f"❌ **{ten_bn_dict[job['Ma_BN']]}**: Không thể xếp thủ thuật ưu tiên ⭐ '{job['Ten_Thu_Thuat']}' do **{may_req}** có số lượng = 0 (đang ngưng hoạt động). Vui lòng điều chỉnh số lượng máy.")
                    else:
                        unscheduled_logs.append(f"❌ **{ten_bn_dict[job['Ma_BN']]}**: Không thể xếp '{job['Ten_Thu_Thuat']}' do **{may_req}** có số lượng = 0 (đang ngưng hoạt động). Vui lòng điều chỉnh số lượng máy.")
                else:
                    may_note = f" hoặc tăng số lượng {may_req} (hiện có {machine_capacities.get(may_req, 1)} máy)" if may_req not in ('', 'Không', 'Không dùng máy') else ""
                    if is_hc_only:
                        unscheduled_logs.append(f"❌ **{ten_bn_dict[job['Ma_BN']]}**: Không kịp xếp thủ thuật ưu tiên ⭐ '{job['Ten_Thu_Thuat']}' trong giờ hành chính ({nv_desc}). Yêu cầu kéo dài thời gian làm trong giờ hành chính, điều chỉnh thêm nhân viên{may_note}.")
                    else:
                        unscheduled_logs.append(f"❌ **{ten_bn_dict[job['Ma_BN']]}**: Không kịp xếp '{job['Ten_Thu_Thuat']}' do vượt ngoài khung giờ làm việc của {nv_desc}. Yêu cầu kéo dài thời gian làm (chỉnh Giờ tan ca / bật Tăng ca), điều chỉnh thêm nhân viên{may_note}.")

            # BƯỚC 4: XẾP THỦ THUẬT THÔNG THƯỜNG TRƯỚC, SAU ĐÓ MỚI XẾP CÁC THỦ THUẬT XẾP CUỐI (THUỶ CHÂM)
            normal_all = [j for j in jobs if not j['Is_Last']]
            last_all = [j for j in jobs if j['Is_Last']]

            prio_jobs = [j for j in normal_all if j['Is_Priority']]
            norm_jobs = [j for j in normal_all if not j['Is_Priority']]
            prio_jobs.sort(key=lambda j: (0 if j['Is_New_BN'] else 1, j['Discharge_Time'], j['Created_At']))
            norm_jobs.sort(key=lambda j: (0 if j['Is_New_BN'] else 1, j['Discharge_Time'], j['Created_At']))

            unsched_prio = sweep_jobs(prio_jobs, allowed_hc)
            for job in unsched_prio:
                append_unsched_log(job, is_hc_only=True)

            unsched_norm = sweep_jobs(norm_jobs, allowed_reg)
            if unsched_norm and staff_has_ot:
                unsched_norm = sweep_jobs(unsched_norm, allowed_ot, restrict_staff=staff_has_ot)
            for job in unsched_norm:
                append_unsched_log(job, is_hc_only=False)

            for job in last_all:
                nonlast_end = bn_nonlast_finish.get(job['Ma_BN'])
                if nonlast_end:
                    job['Earliest_T'] = max(job['Earliest_T'], nonlast_end + d_buffer)

            last_prio = [j for j in last_all if j['Is_Priority']]
            last_norm = [j for j in last_all if not j['Is_Priority']]
            last_prio.sort(key=lambda j: (0 if j['Is_New_BN'] else 1, j['Discharge_Time'], j['Created_At']))
            last_norm.sort(key=lambda j: (0 if j['Is_New_BN'] else 1, j['Discharge_Time'], j['Created_At']))

            unsched_last_prio = sweep_jobs(last_prio, allowed_hc)
            for job in unsched_last_prio:
                append_unsched_log(job, is_hc_only=True)

            unsched_last_norm = sweep_jobs(last_norm, allowed_reg)
            if unsched_last_norm and staff_has_ot:
                unsched_last_norm = sweep_jobs(unsched_last_norm, allowed_ot, restrict_staff=staff_has_ot)
            for job in unsched_last_norm:
                append_unsched_log(job, is_hc_only=False)

            st.session_state.unscheduled_logs = unscheduled_logs
            df_sched = pd.DataFrame(schedule_records)
            st.session_state.df_schedule = df_sched
            st.session_state.sched_config_sig = cur_config_sig
            save_sched_data_db(df_sched, date_str)
            st.rerun()

    df_schedule_ready = False
    if 'df_schedule' in st.session_state:
        df_schedule = st.session_state.df_schedule
        st.success(f"✅ Đã lập xong lịch cho ngày: **{selected_date.strftime('%d/%m/%Y')}**")

        if st.session_state.get('unscheduled_logs'):
            st.error("⚠️ CẢNH BÁO KHÔNG XẾP ĐƯỢC LỊCH (VƯỢT KHUNG GIỜ LÀM VIỆC / THIẾU MÁY)")
            for log in st.session_state.unscheduled_logs:
                st.markdown(f"- {log}")
            st.info("💡 Hướng xử lý: Kéo dài thời gian làm việc (chỉnh **Giờ tan ca** hoặc tích **Tăng ca**), tăng số lượng máy tương ứng hoặc chuyển BN sang BS khác.")

        if df_schedule.empty:
            st.warning("Chưa có thủ thuật nào được xếp lịch trong khung giờ hiện tại.")
        else:
            df_schedule_ready = True
            df_schedule['Start_str'] = df_schedule['Start'].dt.strftime('%H:%M')
            df_schedule['Finish_str'] = df_schedule['Finish'].dt.strftime('%H:%M')

            for _c in ('Thay_Doi', 'Gio_Cu', 'Tang_Ca', 'Uu_Tien'):
                if _c not in df_schedule.columns: df_schedule[_c] = ""
                df_schedule[_c] = df_schedule[_c].fillna("").astype(str).replace("nan", "")

            def _change_note(r):
                parts = []
                if r.get('Uu_Tien'): parts.append(r['Uu_Tien'])
                if r.get('Tang_Ca'): parts.append(r['Tang_Ca'])
                if r['Thay_Doi'] == "Mới": parts.append("🆕 Mới")
                elif r['Thay_Doi'] == "Đổi giờ":
                    gc = f" (cũ: {r['Gio_Cu']})" if r['Gio_Cu'] else ""
                    parts.append(f"⚠️ Đổi giờ{gc}")
                return " · ".join(parts)
            df_schedule['Ghi_Chu_TD'] = df_schedule.apply(_change_note, axis=1)

            def style_schedule_table(df):
                def hl_row(row):
                    note = str(row.get('Ghi chú', ''))
                    if "⚠️" in note:
                        return ['background-color: #FFFBEB; color: #B45309; font-weight: 600;'] * len(row)
                    if "⏰" in note:
                        return ['background-color: #FFF1F2; color: #BE123C; font-weight: 600;'] * len(row)
                    if "⭐" in note:
                        return ['background-color: #EFF6FF; color: #1D4ED8; font-weight: 600;'] * len(row)
                    if "🆕" in note:
                        return ['background-color: #ECFDF5; color: #047857; font-weight: 600;'] * len(row)
                    return [''] * len(row)
                return df.style.apply(hl_row, axis=1)

            _changed = df_schedule[(df_schedule['Ghi_Chu_TD'] != "") & (df_schedule['Loai_Thoi_Gian'] == "Thực hiện")].sort_values(by='Start')
            if not _changed.empty:
                n_moi = sum(1 for _, r in _changed.iterrows() if r['Thay_Doi'] == "Mới")
                n_doi = sum(1 for _, r in _changed.iterrows() if r['Thay_Doi'] == "Đổi giờ")
                n_ut = sum(1 for _, r in _changed.iterrows() if r.get('Uu_Tien'))
                n_tc = sum(1 for _, r in _changed.iterrows() if r.get('Tang_Ca'))
                with st.expander(f"🔔 Chi tiết {len(_changed)} mục ghi chú lịch trình (⭐ {n_ut} ưu tiên · ⏰ {n_tc} tăng ca · 🆕 {n_moi} mới · ⚠️ {n_doi} đổi giờ)", expanded=True):
                    st.caption("ℹ️ Thủ thuật ⭐ Ưu tiên được xếp trước trong giờ hành chính; thủ thuật ngoài giờ hành chính được phân cho nhân viên ⏰ Tăng ca; giờ của BN cũ được giữ nguyên nếu còn nằm trong khung giờ làm việc và tuân thủ quy tắc hiện hành:")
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
            st.download_button("📥 TẢI XUỐNG FILE EXCEL LỊCH PHÂN CÔNG", data=buffer.getvalue(), file_name=f"Lich_YHCT_{selected_date.strftime('%d%m%Y')}.xlsx", type="primary")

# ==========================================
# KHU VỰC 4: TRA CỨU LỊCH TRÌNH CÁ NHÂN & BIỂU ĐỒ GANTT
# ==========================================
if 'df_schedule' in st.session_state and df_schedule_ready:
    with st.container(border=True, key="sec_block_04"):
        section_header("04", "TRA CỨU LỊCH TRÌNH CÁ NHÂN & BIỂU ĐỒ GANTT", f"{len(df_schedule[df_schedule['Loai_Thoi_Gian']=='Thực hiện'])} lượt thực hiện", "#7C3AED", accent="purple")

        col_tc_nv, col_tc_bn = st.columns(2)
        with col_tc_nv:
            with st.container(border=True):
                nv_chon = st.selectbox("👨‍⚕️ Tra cứu lịch Nhân viên:", options=["-- Chọn Nhân viên --"] + list(df_schedule['Ten_NV_Full'].str.replace(" (Theo dõi)", "").unique()))
                if nv_chon != "-- Chọn Nhân viên --":
                    df_nv = df_schedule[df_schedule['Ten_NV_Full'].str.contains(nv_chon, regex=False)].sort_values(by='Start')
                    df_nv_view = df_nv[['Start_str', 'Finish_str', 'Task', 'Ten_BN', 'Ghi_Chu_TD']].rename(
                        columns={'Start_str': 'Bắt đầu', 'Finish_str': 'Kết thúc', 'Task': 'Công việc', 'Ten_BN': 'Bệnh nhân', 'Ghi_Chu_TD': 'Ghi chú'}
                    ).reset_index(drop=True)
                    df_nv_view.insert(0, 'STT', range(1, len(df_nv_view) + 1))
                    st.dataframe(style_schedule_table(df_nv_view), hide_index=True, use_container_width=True)

        with col_tc_bn:
            with st.container(border=True):
                bn_chon = st.selectbox("🛏️ Tra cứu lịch Bệnh nhân:", options=["-- Chọn Bệnh nhân --"] + list(df_schedule['Ten_BN'].unique()))
                if bn_chon != "-- Chọn Bệnh nhân --":
                    df_bn = df_schedule[df_schedule['Ten_BN'] == bn_chon].sort_values(by='Start')
                    df_bn_view = df_bn[['Start_str', 'Finish_str', 'Task', 'Ten_NV_Full', 'Ghi_Chu_TD']].rename(
                        columns={'Start_str': 'Bắt đầu', 'Finish_str': 'Kết thúc', 'Task': 'Thủ thuật', 'Ten_NV_Full': 'Nhân viên phụ trách', 'Ghi_Chu_TD': 'Ghi chú'}
                    ).reset_index(drop=True)
                    df_bn_view.insert(0, 'STT', range(1, len(df_bn_view) + 1))
                    st.dataframe(style_schedule_table(df_bn_view), hide_index=True, use_container_width=True)

        with st.expander("📊 HIỂN THỊ / THU GỌN BIỂU ĐỒ GANTT", expanded=False):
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
        st.info("📌 **Đã điều chỉnh số lượng máy thực tế:** " + " · ".join(diff_msgs))
    if zero_msgs:
        st.warning("⚠️ **Máy đang ngưng hoạt động (SL = 0):** " + ", ".join(zero_msgs) + " — Các thủ thuật dùng máy này sẽ không thể xếp lịch.")

    with st.expander(f"🎛️ Bấm để mở / thu gọn bảng điều chỉnh số lượng máy ({total_may} / {total_def} máy đang hoạt động)", expanded=False):
        col_m_info, col_m_reset = st.columns([3.5, 1.2])
        with col_m_info:
            if st.session_state.is_admin:
                st.caption(f"🛡️ **Đang ở chế độ Admin:** Mọi thay đổi số lượng máy tại đây sẽ tự động lưu thành **mặc định mới** (không bị reset lại). Tổng mặc định hiện tại: **{total_def}** máy.")
            else:
                st.caption(f"⚙️ Nhập số lượng máy thực tế hoạt động trong ngày (mặc định tổng **{total_def}** máy). Thuật toán sẽ xếp lịch dựa trên số lượng máy bạn nhập (nhập **0** nếu máy đang bảo trì/hỏng).")
        with col_m_reset:
            if st.button("🔄 Khôi phục mặc định", use_container_width=True, key="btn_reset_may"):
                st.session_state.may_data = get_default_may()
                st.session_state.may_ver = st.session_state.get('may_ver', 0) + 1
                st.session_state.may_ed_ver = st.session_state.get('may_ed_ver', 0) + 1
                save_may_data_db(st.session_state.may_data, date_str)
                st.rerun()

        tab_m_quick, tab_m_detail = st.tabs(["🎛️ Điều chỉnh nhanh theo ô số", "📋 Bảng chi tiết & Ghi chú tình trạng máy"])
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
                                f"🎛️ {r_m['Ten_May']} (MĐ: {def_sl})",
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

_footer_logo_html = f"<img src='{_LOGO_DATA_URI}' alt='reTIME' style='width:20px;height:20px;vertical-align:middle;margin-right:8px;border-radius:4px;'>" if _LOGO_DATA_URI else ""
st.markdown(f"""
<div class='retime-footer'>
    {_footer_logo_html}XÂY DỰNG BỞI <span style='color: #0284C7;'>BS. MAI HUỲNH NGỌC TÂN</span> — <span style='color: #7C3AED;'>BS. LÊ UYÊN PHƯƠNG VY</span>
</div>
""", unsafe_allow_html=True)
