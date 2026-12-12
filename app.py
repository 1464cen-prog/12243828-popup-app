"""팝업 한 장에
게시물 글 붙여넣기 → AI 칸 채우기 → 원문과 대조해 확인·저장 → 즐겨찾기 → 방문일 동선 짜기
"""

import html
import json
import uuid
from datetime import date, datetime, time
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests
import streamlit as st

# ---------------------------------------------------------------
# 설정
# ---------------------------------------------------------------
POPUP_FILE = Path("popups.json")   # 팝업 저장소
ROUTE_FILE = Path("routes.json")   # 동선 저장소
RESERVATION_OPTIONS = ["확인 필요", "필수", "선택", "없음"]
SOON_DAYS = 3                      # 종료까지 며칠 남으면 "곧 종료"로 볼지
KST = ZoneInfo("Asia/Seoul")       # 서버 시간대와 상관없이 한국 날짜 기준
PAGES = ["📋 목록", "➕ 추가·수정", "🗺️ 동선"]
FIELD_LABELS = {
    "name": "이름", "address": "주소", "start_date": "시작일", "end_date": "종료일",
    "open_time": "운영 시작", "close_time": "운영 종료", "reservation": "예약 여부",
}
STATUS_ICON = {"오픈 예정": "🔵", "운영 중": "🟢", "곧 종료": "🟠", "종료": "⚫", "확인 필요": "⚪"}
STATUS_ORDER = ["곧 종료", "운영 중", "오픈 예정", "확인 필요", "종료"]

st.set_page_config(page_title="팝업 한 장에", page_icon="🗓️", layout="centered")


# ---------------------------------------------------------------
# 화면 꾸미기 (CSS)
# ---------------------------------------------------------------
st.html("""
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css">
<style>
html, body, [class*="css"], .stMarkdown, button, input, textarea, select {
  font-family: "Pretendard", -apple-system, "Apple SD Gothic Neo", sans-serif !important;
}
.block-container { max-width: 720px; padding-top: 3.6rem; padding-bottom: 4rem; }

/* 다크 모드여도 항상 밝은 화면: 배경·글자·버튼·입력칸 색을 직접 지정 */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
  background: #FFF7F2 !important; color: #2A2328 !important;
}
.stApp p, .stApp span, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stMarkdownContainer"], .stApp [data-testid="stCaptionContainer"] {
  color: #2A2328;
}
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] * { color: #6B5F66 !important; }
.stApp .stButton button, .stApp .stLinkButton a, .stApp [data-testid="stFormSubmitButton"] button {
  background: #FFFFFF !important; color: #2A2328 !important; border: 1px solid #E8D3DB !important;
}
.stApp .stButton button p, .stApp .stLinkButton a p, .stApp [data-testid="stFormSubmitButton"] button p { color: inherit !important; }
.stApp .stButton button[kind="primary"], .stApp [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"],
.stApp button[data-testid="stBaseButton-primary"], .stApp button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: #E5487D !important; color: #FFFFFF !important; border-color: #E5487D !important;
}
.stApp button:disabled { opacity: .45; }
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"],
.stApp [data-baseweb="textarea"], .stApp [data-baseweb="base-input"] {
  background: #FFFFFF !important; color: #2A2328 !important; -webkit-text-fill-color: #2A2328 !important;
}
.stApp input::placeholder, .stApp textarea::placeholder { color: #A8999F !important; -webkit-text-fill-color: #A8999F !important; }
.stApp [data-testid="stExpander"] details, .stApp [data-testid="stExpander"] summary { background: #FFFFFF !important; color: #2A2328 !important; }
.stApp pre, .stApp code, .stApp [data-testid="stText"] { background: #FBF3F6 !important; color: #2A2328 !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] ul, [data-baseweb="menu"] { background: #FFFFFF !important; color: #2A2328 !important; }
.stApp [data-baseweb="tag"] { background: #E5487D !important; }
.stApp [data-baseweb="tag"] span { color: #FFFFFF !important; }
.stApp [data-testid="stRadioOption"]:not([data-selected="true"]) p { color: #2A2328 !important; }
/* 날짜·시간·선택 칸의 바깥 틀 */
.stApp [data-baseweb="input"] > div, .stApp [data-baseweb="select"] > div,
.stApp [data-testid="stDateInput"] div[data-baseweb], .stApp [data-testid="stTimeInput"] div[data-baseweb] {
  background: #FFFFFF !important; color: #2A2328 !important; border-color: #E8D3DB !important;
}
.stApp [data-baseweb="select"] input { background: transparent !important; }
.stApp [data-baseweb="select"] svg, .stApp [data-testid="stDateInput"] svg { fill: #8A7F85 !important; color: #8A7F85 !important; }
.stApp [data-testid="stDateInputField"], .stApp [data-testid="stTimeInputTimeDisplay"],
.stApp [data-testid="stTimeInput"] [data-testid$="Field"],
.stApp [data-testid="stMultiSelect"] .react-aria-ComboBox > div,
.stApp [data-testid="stSelectbox"] .react-aria-ComboBox > div {
  background: #FFFFFF !important; color: #2A2328 !important; border-color: #E8D3DB !important;
}
.stApp [data-testid="stMultiSelect"] input, .stApp [data-testid="stSelectbox"] input { background: transparent !important; }
.stApp [data-testid="stDateInput"] *, .stApp [data-testid="stTimeInput"] * { color: #2A2328; }
/* 안내 상자 (경고·성공·정보·오류) */
.stApp [data-testid="stAlertContainer"] { border: none !important; }
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background: #FFF3DC !important; }
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background: #E6F7EE !important; }
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) { background: #E8F0FF !important; }
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { background: #FDE8E8 !important; }
.stApp [data-testid="stAlertContentWarning"] * { color: #8A5300 !important; }
.stApp [data-testid="stAlertContentSuccess"] * { color: #15803D !important; }
.stApp [data-testid="stAlertContentInfo"] * { color: #1D4ED8 !important; }
.stApp [data-testid="stAlertContentError"] * { color: #B42318 !important; }
/* 테두리 색 */
.stApp [data-testid="stVerticalBlockBorderWrapper"], .stApp [data-testid="stExpander"] details {
  border-color: #F0DCE4 !important;
}
.stApp .hero, .stApp .hero * { color: #FFFFFF !important; }
.stApp .stop-num { color: #FFFFFF !important; }

/* 상단 배너 */
.hero {
  background: linear-gradient(135deg, #FF8FB1 0%, #E5487D 55%, #B83A8F 100%);
  border-radius: 22px; padding: 22px 24px; color: #fff; margin-bottom: 14px;
  box-shadow: 0 10px 28px rgba(229, 72, 125, .25);
}
.hero-title { font-size: 1.55rem; font-weight: 800; letter-spacing: -0.02em; }
.hero-sub { font-size: .92rem; opacity: .92; margin-top: 4px; }

/* 화면 전환 탭 (radio를 알약 모양으로) */
div[role="radiogroup"] { gap: 6px; flex-wrap: wrap; }
[data-testid="stRadioOption"] {
  background: #fff; border: 1px solid #F2D7E0; border-radius: 999px;
  padding: 7px 15px !important; margin: 0 !important; cursor: pointer;
}
[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none !important; }
[data-testid="stRadioOption"][data-selected="true"] { background: #E5487D; border-color: #E5487D; }
[data-testid="stRadioOption"][data-selected="true"] p { color: #fff !important; font-weight: 700; }

/* 휴대폰에서도 버튼·날짜 칸을 가로로 나란히 */
[data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px !important; }
[data-testid="stColumn"] { min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }
[data-testid="stColumn"] button, [data-testid="stColumn"] a { padding-left: 4px; padding-right: 4px; }

/* 카드 */
[data-testid="stVerticalBlockBorderWrapper"]:has(.card-head),
[data-testid="stVerticalBlockBorderWrapper"]:has(.stop-head) {
  background: #fff; border: 1px solid #F3E3E8 !important; border-radius: 18px;
  box-shadow: 0 4px 14px rgba(42, 35, 40, .05);
}
.card-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.card-title { font-size: 1.06rem; font-weight: 700; letter-spacing: -0.01em; }
.card-title .star { color: #F5A623; margin-right: 4px; }
.meta { display: flex; flex-wrap: wrap; gap: 6px 14px; margin-top: 8px;
        font-size: .86rem; color: #6B5F66; }
.need { color: #C2410C; background: #FFF1E6; border-radius: 6px; padding: 0 6px; }

/* 운영 상태 배지 */
.pill { display: inline-block; white-space: nowrap; font-size: .78rem; font-weight: 700;
        padding: 4px 10px; border-radius: 999px; }
.pill-open { background: #E6F7EE; color: #15803D; }
.pill-soon { background: #FFF1E0; color: #C2410C; }
.pill-before { background: #E8F0FF; color: #1D4ED8; }
.pill-closed { background: #EFEDEE; color: #6B6467; }
.pill-unknown { background: #F6F2F4; color: #8A7F85; }

/* 요약 칩 */
.summary { display: flex; gap: 8px; flex-wrap: wrap; margin: 4px 0 10px; }
.summary .chip { background: #fff; border: 1px solid #F2D7E0; border-radius: 12px;
                 padding: 8px 12px; font-size: .82rem; color: #6B5F66; }
.summary .chip b { display: block; font-size: 1.15rem; color: #2A2328; }

/* 동선 번호 */
.stop-head { display: flex; align-items: center; gap: 10px; }
.stop-num { width: 30px; height: 30px; border-radius: 50%; background: #E5487D; color: #fff;
            display: inline-flex; align-items: center; justify-content: center;
            font-weight: 800; font-size: .9rem; flex-shrink: 0; }
.stop-name { font-weight: 700; font-size: 1.02rem; }

/* 버튼·입력칸 둥글게 */
.stButton button, .stLinkButton a, [data-testid="stFormSubmitButton"] button {
  border-radius: 12px !important; font-weight: 600;
}
[data-testid="stForm"] { background: #fff; border-radius: 18px; border: 1px solid #F3E3E8; }
.section-label { font-weight: 800; font-size: 1.05rem; margin: 10px 0 4px; }
</style>
""")


def esc(value) -> str:
    """사용자가 입력한 값은 화면에 그대로 HTML로 넣지 않는다."""
    return html.escape(str(value))


def or_need(value) -> str:
    return esc(value) if value else '<span class="need">확인 필요</span>'


PILL_CLASS = {"운영 중": "open", "곧 종료": "soon", "오픈 예정": "before",
              "종료": "closed", "확인 필요": "unknown"}


def pill(status: str) -> str:
    return f'<span class="pill pill-{PILL_CLASS[status]}">{STATUS_ICON[status]} {status}</span>'


def today() -> date:
    return datetime.now(KST).date()


# ---------------------------------------------------------------
# 저장소 읽기·쓰기 (일반 코드)
# ---------------------------------------------------------------
def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def save_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def to_date(value) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except (ValueError, TypeError):
        return None


def to_time(value) -> time | None:
    try:
        return time.fromisoformat(value) if value else None
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------
# 규칙: 입력값 검사, 운영 상태, 방문 경고
# ---------------------------------------------------------------
def validate(p: dict) -> list[str]:
    errors = []
    if not p["name"].strip():
        errors.append("이름을 입력해 주세요.")
    s, e = to_date(p["start_date"]), to_date(p["end_date"])
    if s and e and e < s:
        errors.append("종료일이 시작일보다 앞설 수 없어요.")
    o, c = to_time(p["open_time"]), to_time(p["close_time"])
    if o and c and c <= o:
        errors.append("운영 종료 시각은 시작 시각보다 늦어야 해요.")
    return errors


def popup_status(p: dict, on: date) -> str:
    """기준 날짜에 이 팝업이 어떤 상태인지 계산한다. 저장하지 않고 매번 계산."""
    s, e = to_date(p.get("start_date")), to_date(p.get("end_date"))
    if not s or not e:
        return "확인 필요"
    if on < s:
        return "오픈 예정"
    if on > e:
        return "종료"
    if (e - on).days <= SOON_DAYS:
        return "곧 종료"
    return "운영 중"


def visit_warning(p: dict, visit: date, at: time | None) -> str | None:
    """방문일·예정 시각이 운영 기간·시간 밖이면 경고 문구를 돌려준다."""
    s, e = to_date(p.get("start_date")), to_date(p.get("end_date"))
    o, c = to_time(p.get("open_time")), to_time(p.get("close_time"))
    if not (s and e and o and c):
        return "운영 기간이나 시간이 '확인 필요'예요. 원문을 다시 확인해 주세요."
    if not (s <= visit <= e):
        return f"이 날은 운영 기간({s} ~ {e})이 아니에요."
    if at and not (o <= at < c):
        return f"닫았을 수 있어요. 운영시간은 {o:%H:%M} ~ {c:%H:%M}이에요."
    return None


def map_url(address: str) -> str:
    return "https://map.kakao.com/link/search/" + quote(address)


# ---------------------------------------------------------------
# AI 칸 채우기 (생성형 AI: Google Gemini)
# ---------------------------------------------------------------
def get_secret(name: str, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:  # 비밀 설정 파일이 아예 없을 때
        return default


def build_prompt(raw_text: str) -> str:
    return f"""너는 팝업스토어 게시물에서 정보를 뽑아 JSON으로 정리한다.
오늘 날짜는 {today().isoformat()}이다. 게시물에 연도가 없으면 오늘 기준으로 가장 가까운 연도를 쓴다.

규칙:
- 게시물에 적힌 내용만 쓴다. 적혀 있지 않은 값은 추측하지 말고 null로 둔다.
- 장소 이름만 있고 도로명·지번 주소가 없으면 address는 null이다.
- 날짜는 YYYY-MM-DD, 시각은 24시간제 HH:MM으로 쓴다.
- reservation은 "필수", "선택", "없음" 중 하나 또는 null이다.
  사전예약만 가능하면 "필수", 예약과 현장 입장이 모두 가능하면 "선택",
  예약 없이 자유 입장이면 "없음"이다.

출력 형식(이 키만 사용):
{{"name": ..., "address": ..., "start_date": ..., "end_date": ...,
 "open_time": ..., "close_time": ..., "reservation": ...}}

게시물:
\"\"\"{raw_text}\"\"\""""


def normalize_ai(data) -> dict:
    """AI 답을 그대로 믿지 않고, 형식이 맞는 값만 남긴다. 나머지는 '확인 필요'."""
    if not isinstance(data, dict):
        raise RuntimeError("AI 응답 형식을 읽지 못했어요.")
    out = {
        "name": str(data.get("name") or "").strip(),
        "address": str(data.get("address") or "").strip(),
    }
    for k in ("start_date", "end_date"):
        d = to_date(data.get(k))
        out[k] = d.isoformat() if d else None
    for k in ("open_time", "close_time"):
        t = to_time(data.get(k))
        out[k] = t.strftime("%H:%M") if t else None
    res = data.get("reservation")
    out["reservation"] = res if res in RESERVATION_OPTIONS else "확인 필요"
    return out


def ai_fill(raw_text: str) -> dict:
    """게시물 글로 칸 초안을 만든다. 실패하면 RuntimeError."""
    key = str(get_secret("GEMINI_API_KEY") or "").strip()  # 복사할 때 섞인 공백 제거
    if not key:
        raise RuntimeError("AI 키가 설정되지 않아 AI를 쓸 수 없어요.")
    model = str(get_secret("GEMINI_MODEL", "gemini-3.1-flash-lite")).strip()
    thinking = str(get_secret("GEMINI_THINKING", "low")).strip().lower()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    config = {"responseMimeType": "application/json", "temperature": 0}
    if thinking and thinking != "off":
        # 게시물 정리는 깊게 생각할 일이 아니라, 생각 수준을 낮춰 응답을 빠르게 한다
        config["thinkingConfig"] = {"thinkingLevel": thinking}
    body = {"contents": [{"parts": [{"text": build_prompt(raw_text)}]}], "generationConfig": config}

    def call(payload):
        try:
            return requests.post(url, headers={"x-goog-api-key": key}, json=payload, timeout=90)
        except requests.Timeout:
            raise RuntimeError("AI 응답이 90초 안에 오지 않았어요. 잠시 뒤 다시 시도하거나 더 가벼운 모델로 바꿔 주세요.")
        except requests.RequestException as err:
            raise RuntimeError(f"AI에 연결하지 못했어요 ({type(err).__name__}).")

    r = call(body)
    if r.status_code == 400 and "thinkingConfig" in config:
        # 생각 수준 설정을 받지 않는 모델이면 설정 없이 한 번 더 시도한다
        config.pop("thinkingConfig")
        r = call(body)
    if r.status_code == 429:
        raise RuntimeError("AI 무료 사용량을 잠시 초과했어요.")
    if r.status_code == 404:
        raise RuntimeError(f"모델 '{model}'을(를) 찾지 못했어요. Secrets의 GEMINI_MODEL을 확인해 주세요.")
    if r.status_code != 200:
        raise RuntimeError(f"AI 응답 오류가 났어요 (코드 {r.status_code}).")
    try:
        parts = r.json()["candidates"][0]["content"]["parts"]
        text = [p["text"] for p in parts if p.get("text") and not p.get("thought")][-1]
        return normalize_ai(json.loads(text))
    except (KeyError, IndexError, TypeError, ValueError):
        raise RuntimeError("AI 응답 형식을 읽지 못했어요.")


def missing_labels(p: dict) -> list[str]:
    missing = [FIELD_LABELS[k] for k in FIELD_LABELS if k != "reservation" and not p.get(k)]
    if p.get("reservation") == "확인 필요":
        missing.append("예약 여부")
    return missing


# ---------------------------------------------------------------
# 화면 상태와 버튼 동작
# ---------------------------------------------------------------
defaults = {"page": PAGES[0], "editing_id": None, "draft": None, "ai_note": None,
            "form_ver": 0, "flash": None}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)


def go_edit(pid: str):
    st.session_state.update(editing_id=pid, draft=None, ai_note=None, page=PAGES[1])
    st.session_state.form_ver += 1


def cancel_edit():
    st.session_state.update(editing_id=None, draft=None, ai_note=None)
    st.session_state.form_ver += 1


def toggle_favorite(pid: str):
    popups = load_json(POPUP_FILE, [])
    for p in popups:
        if p["id"] == pid:
            p["favorite"] = not p.get("favorite", False)
    save_json(POPUP_FILE, popups)


def move_stop(work_key: str, i: int, step: int):
    work = st.session_state[work_key]
    j = i + step
    if 0 <= j < len(work):
        work[i], work[j] = work[j], work[i]


popups = load_json(POPUP_FILE, [])
by_id = {p["id"]: p for p in popups}

st.markdown('<div class="hero"><div class="hero-title">🗓️ 팝업 한 장에</div>'
            '<div class="hero-sub">가고 싶은 팝업을 모아 두고, 헛걸음 없이 방문 계획을 세워요.</div></div>',
            unsafe_allow_html=True)
st.radio("화면", PAGES, horizontal=True, key="page", label_visibility="collapsed")

if st.session_state.flash:
    st.success(st.session_state.flash)
    st.session_state.flash = None


# ===============================================================
# 📋 목록 화면
# ===============================================================
if st.session_state.page == PAGES[0]:
    now = today()
    if not popups:
        st.info("아직 저장한 팝업이 없어요. '➕ 추가·수정'에서 첫 팝업을 추가해 보세요.")
    else:
        counts = {s: 0 for s in ["운영 중", "곧 종료", "오픈 예정"]}
        for p in popups:
            s = popup_status(p, now)
            if s in counts:
                counts[s] += 1
        favs = sum(1 for p in popups if p.get("favorite"))
        chips = "".join(f'<div class="chip"><b>{n}</b>{label}</div>' for label, n in
                        [("즐겨찾기", favs), *counts.items()])
        st.markdown(f'<div class="summary">{chips}</div>', unsafe_allow_html=True)
        st.caption(f"오늘({now}) 기준 · 즐겨찾기가 위에 보여요")

    ordered = sorted(
        popups,
        key=lambda p: (not p.get("favorite"), STATUS_ORDER.index(popup_status(p, now)),
                       p.get("end_date") or "9999"),
    )
    for p in ordered:
        status = popup_status(p, now)
        star = '<span class="star">★</span>' if p.get("favorite") else ""
        with st.container(border=True):
            st.markdown(
                f'<div class="card-head"><div class="card-title">{star}{esc(p["name"])}</div>'
                f'{pill(status)}</div>'
                f'<div class="meta"><span>📅 {or_need(p.get("start_date"))} ~ {or_need(p.get("end_date"))}</span>'
                f'<span>🕒 {or_need(p.get("open_time"))} ~ {or_need(p.get("close_time"))}</span>'
                f'<span>🎟️ 예약 {or_need(None if p.get("reservation") == "확인 필요" else p.get("reservation"))}</span></div>'
                f'<div class="meta"><span>📍 {or_need(p.get("address"))}</span></div>',
                unsafe_allow_html=True,
            )
            c1, c2, c3 = st.columns(3)
            c1.button("★ 해제" if p.get("favorite") else "☆ 즐겨찾기", key=f"fav_{p['id']}",
                      on_click=toggle_favorite, args=(p["id"],), use_container_width=True)
            c2.button("수정", key=f"edit_{p['id']}", on_click=go_edit, args=(p["id"],),
                      use_container_width=True)
            if p.get("address"):
                c3.link_button("🗺️ 지도", map_url(p["address"]), use_container_width=True)
            if p.get("raw_text"):
                with st.expander("원문 보기"):
                    st.text(p["raw_text"])


# ===============================================================
# ➕ 추가·수정 화면
# ===============================================================
elif st.session_state.page == PAGES[1]:
    editing = by_id.get(st.session_state.editing_id)
    ver = st.session_state.form_ver

    if not editing:
        st.markdown('<div class="section-label">① 게시물 글 붙여넣기</div>', unsafe_allow_html=True)
        raw = st.text_area("게시물 글", key=f"raw_{ver}", height=140,
                           placeholder="SNS 게시물의 글을 복사해 붙여넣으세요.")
        if st.button("✨ AI로 칸 채우기", type="primary", use_container_width=True):
            if not raw.strip():
                st.warning("게시물 글을 먼저 붙여넣어 주세요.")  # 빈 입력이면 AI를 부르지 않는다
            else:
                try:
                    with st.spinner("게시물을 정리하는 중..."):
                        draft = ai_fill(raw)
                    st.session_state.ai_note = None
                except RuntimeError as err:
                    draft = {}
                    st.session_state.ai_note = f"{err} 원문은 그대로 두었으니 아래 칸을 직접 채워 주세요."
                draft["raw_text"] = raw
                st.session_state.draft = draft
                st.session_state.form_ver += 1
                st.rerun()

    draft = st.session_state.draft
    if st.session_state.ai_note:
        st.warning(st.session_state.ai_note)
    elif draft:
        missing = missing_labels(draft)
        if missing:
            st.warning("원문에서 찾지 못한 항목(확인 필요): " + ", ".join(missing))
        st.info("AI가 채운 칸을 아래 원문과 대조해 확인한 뒤 저장하세요.")
        st.text(draft["raw_text"])

    st.markdown(f'<div class="section-label">{"✏️ 팝업 수정" if editing else "② 원문과 대조해 확인·저장"}</div>', unsafe_allow_html=True)
    base = editing or {
        "name": "", "address": "", "start_date": None, "end_date": None,
        "open_time": None, "close_time": None, "reservation": "확인 필요", "raw_text": "",
        **(draft or {}),
    }

    with st.form(key=f"form_{ver}"):
        name = st.text_input("이름 *", value=base["name"])
        address = st.text_input("주소", value=base["address"], placeholder="비어 있으면 확인 필요")
        c1, c2 = st.columns(2)
        start_date = c1.date_input("시작일", value=to_date(base["start_date"]), format="YYYY-MM-DD")
        end_date = c2.date_input("종료일", value=to_date(base["end_date"]), format="YYYY-MM-DD")
        c3, c4 = st.columns(2)
        open_time = c3.time_input("운영 시작", value=to_time(base["open_time"]), step=1800)
        close_time = c4.time_input("운영 종료", value=to_time(base["close_time"]), step=1800)
        reservation = st.selectbox("예약 여부", RESERVATION_OPTIONS,
                                   index=RESERVATION_OPTIONS.index(base["reservation"]))
        raw_text = st.text_area("원문", value=base["raw_text"], height=90,
                                help="나중에 다시 대조할 수 있도록 함께 저장해요.")
        submitted = st.form_submit_button("저장", type="primary", use_container_width=True)

    if submitted:
        popup = {
            "id": editing["id"] if editing else uuid.uuid4().hex[:8],
            "name": name.strip(),
            "address": address.strip(),
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "open_time": open_time.strftime("%H:%M") if open_time else None,
            "close_time": close_time.strftime("%H:%M") if close_time else None,
            "reservation": reservation,
            "raw_text": raw_text,
            "favorite": editing.get("favorite", False) if editing else False,
        }
        errors = validate(popup)
        if errors:
            for e in errors:
                st.error(e)  # 저장하지 않고 입력값은 그대로 둔다
        else:
            if editing:
                popups = [popup if p["id"] == popup["id"] else p for p in popups]
            else:
                popups.append(popup)
            save_json(POPUP_FILE, popups)
            st.session_state.update(editing_id=None, draft=None, ai_note=None,
                                    flash=f"'{popup['name']}'을(를) 저장했어요.")
            st.session_state.form_ver += 1
            st.rerun()

    if editing or draft:
        st.button("취소", on_click=cancel_edit, use_container_width=True)


# ===============================================================
# 🗺️ 동선 화면
# ===============================================================
else:
    visit = st.date_input("방문일", value=today(), format="YYYY-MM-DD")
    iso = visit.isoformat()
    routes = load_json(ROUTE_FILE, {})

    work_key = f"work_{iso}"
    if work_key not in st.session_state:
        st.session_state[work_key] = [dict(s) for s in routes.get(iso, {}).get("stops", [])]
    work = st.session_state[work_key]
    work[:] = [s for s in work if s["popup_id"] in by_id]  # 지워진 팝업은 뺀다

    candidates = [p["id"] for p in popups if p.get("favorite")]
    candidates += [s["popup_id"] for s in work if s["popup_id"] not in candidates]
    if not candidates:
        st.info("목록에서 가고 싶은 팝업에 ☆ 즐겨찾기를 먼저 눌러 주세요.")
    else:
        chosen = st.multiselect(
            "갈 팝업 고르기 (즐겨찾기 중에서)", candidates,
            default=[s["popup_id"] for s in work],
            format_func=lambda pid: by_id[pid]["name"], key=f"pick_{iso}",
            placeholder="갈 팝업을 골라 주세요",
        )
        # 고른 목록과 동선을 맞춘다. 순서는 동선에서 정한 순서를 유지하고, 새로 고른 건 뒤에 붙인다.
        work[:] = [s for s in work if s["popup_id"] in chosen]
        for pid in chosen:
            if pid not in [s["popup_id"] for s in work]:
                work.append({"popup_id": pid, "time": by_id[pid].get("open_time") or "12:00"})

        warnings = 0
        for i, stop in enumerate(work):
            p = by_id[stop["popup_id"]]
            with st.container(border=True):
                st.markdown(
                    f'<div class="stop-head"><span class="stop-num">{i + 1}</span>'
                    f'<span class="stop-name">{esc(p["name"])}</span>'
                    f'{pill(popup_status(p, visit))}</div>',
                    unsafe_allow_html=True,
                )
                t = st.time_input("예정 시각", value=to_time(stop["time"]), step=600,
                                  key=f"time_{iso}_{p['id']}")
                stop["time"] = t.strftime("%H:%M") if t else None
                warn = visit_warning(p, visit, t)
                if warn:
                    warnings += 1
                    st.warning(warn)
                else:
                    st.caption("✅ 운영 시간 안이에요")
                c1, c2, c3 = st.columns(3)
                c1.button("↑ 위로", key=f"up_{iso}_{i}", on_click=move_stop,
                          args=(work_key, i, -1), disabled=i == 0, use_container_width=True)
                c2.button("↓ 아래로", key=f"down_{iso}_{i}", on_click=move_stop,
                          args=(work_key, i, 1), disabled=i == len(work) - 1,
                          use_container_width=True)
                if p.get("address"):
                    c3.link_button("🗺️ 지도", map_url(p["address"]), use_container_width=True)

        if work and st.button("동선 저장", type="primary", use_container_width=True):
            routes[iso] = {
                "id": routes.get(iso, {}).get("id") or uuid.uuid4().hex[:8],
                "visit_date": iso,
                "stops": [dict(s) for s in work],
            }
            save_json(ROUTE_FILE, routes)
            note = f" 경고가 {warnings}곳 있어요. 순서나 시각을 다시 확인해 보세요." if warnings else ""
            st.session_state.flash = f"{iso} 동선을 저장했어요.{note}"
            st.rerun()
