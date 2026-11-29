"""팝업 한 장에 - 1단계: 직접 입력 → 저장 → 목록 → 다시 열어 수정"""

import json
import uuid
from datetime import date, time
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------
# 설정
# ---------------------------------------------------------------
DATA_FILE = Path("popups.json")  # 저장한 팝업을 보관하는 파일
RESERVATION_OPTIONS = ["확인 필요", "필수", "선택", "없음"]

st.set_page_config(page_title="팝업 한 장에", page_icon="🗓️", layout="centered")


# ---------------------------------------------------------------
# 저장소: 파일 읽기·쓰기 (일반 코드)
# ---------------------------------------------------------------
def load_popups() -> list[dict]:
    """저장 파일에서 팝업 목록을 읽는다. 파일이 없거나 깨졌으면 빈 목록."""
    if not DATA_FILE.exists():
        return []
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_popups(popups: list[dict]) -> None:
    """팝업 목록 전체를 저장 파일에 쓴다."""
    DATA_FILE.write_text(
        json.dumps(popups, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def find_popup(popups: list[dict], popup_id: str) -> dict | None:
    return next((p for p in popups if p["id"] == popup_id), None)


# ---------------------------------------------------------------
# 입력값 검사 (규칙)
# ---------------------------------------------------------------
def validate(popup: dict) -> list[str]:
    """저장하기 전에 지켜야 할 규칙을 검사하고, 문제 목록을 돌려준다."""
    errors = []
    if not popup["name"].strip():
        errors.append("이름을 입력해 주세요.")
    if popup["end_date"] < popup["start_date"]:
        errors.append("종료일이 시작일보다 앞설 수 없어요.")
    if popup["close_time"] <= popup["open_time"]:
        errors.append("운영 종료 시각은 시작 시각보다 늦어야 해요.")
    return errors


# ---------------------------------------------------------------
# 화면 상태
# ---------------------------------------------------------------
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None  # None이면 새 팝업 추가 모드
if "flash" not in st.session_state:
    st.session_state.flash = None  # 저장 후 한 번만 보여줄 안내 문구

popups = load_popups()
editing = find_popup(popups, st.session_state.editing_id)

st.title("🗓️ 팝업 한 장에")
st.caption("가고 싶은 팝업을 모아 두고, 헛걸음 없이 방문 계획을 세워요.")

if st.session_state.flash:
    st.success(st.session_state.flash)
    st.session_state.flash = None


# ---------------------------------------------------------------
# 입력·수정 화면
# ---------------------------------------------------------------
st.subheader("✏️ 팝업 수정" if editing else "➕ 팝업 추가")

# 수정 중이면 저장된 값을, 아니면 기본값을 칸에 넣는다.
base = editing or {
    "name": "",
    "address": "",
    "start_date": date.today().isoformat(),
    "end_date": date.today().isoformat(),
    "open_time": "11:00",
    "close_time": "20:00",
    "reservation": "확인 필요",
    "raw_text": "",
}

# 수정 대상이 바뀌면 칸을 새로 채우도록 form의 key를 다르게 준다.
with st.form(key=f"popup_form_{st.session_state.editing_id or 'new'}"):
    name = st.text_input("이름 *", value=base["name"])
    address = st.text_input("주소", value=base["address"])

    col1, col2 = st.columns(2)
    start_date = col1.date_input("시작일", value=date.fromisoformat(base["start_date"]))
    end_date = col2.date_input("종료일", value=date.fromisoformat(base["end_date"]))

    col3, col4 = st.columns(2)
    open_time = col3.time_input("운영 시작", value=time.fromisoformat(base["open_time"]))
    close_time = col4.time_input("운영 종료", value=time.fromisoformat(base["close_time"]))

    reservation = st.selectbox(
        "예약 여부",
        RESERVATION_OPTIONS,
        index=RESERVATION_OPTIONS.index(base["reservation"]),
    )
    raw_text = st.text_area(
        "원문 (게시물 글)", value=base["raw_text"], height=100,
        help="나중에 다시 대조할 수 있도록 게시물 글을 함께 남겨요.",
    )

    submitted = st.form_submit_button("저장", type="primary", use_container_width=True)

if submitted:
    popup = {
        "id": editing["id"] if editing else uuid.uuid4().hex[:8],
        "name": name.strip(),
        "address": address.strip(),
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "open_time": open_time.strftime("%H:%M"),
        "close_time": close_time.strftime("%H:%M"),
        "reservation": reservation,
        "raw_text": raw_text,
        "favorite": editing["favorite"] if editing else False,
    }
    errors = validate(popup)
    if errors:
        # 규칙에 어긋나면 저장하지 않고, 입력값은 화면에 그대로 둔다.
        for e in errors:
            st.error(e)
    else:
        if editing:
            popups = [popup if p["id"] == popup["id"] else p for p in popups]
            st.session_state.flash = f"'{popup['name']}' 수정 내용을 저장했어요."
        else:
            popups.append(popup)
            st.session_state.flash = f"'{popup['name']}'을(를) 저장했어요."
        save_popups(popups)
        st.session_state.editing_id = None
        st.rerun()

if editing and st.button("수정 취소", use_container_width=True):
    st.session_state.editing_id = None
    st.rerun()


# ---------------------------------------------------------------
# 목록·상세 화면
# ---------------------------------------------------------------
st.divider()
st.subheader(f"📋 저장한 팝업 ({len(popups)})")

if not popups:
    st.info("아직 저장한 팝업이 없어요. 위에서 첫 팝업을 추가해 보세요.")

for p in sorted(popups, key=lambda x: x["start_date"]):
    with st.expander(f"{p['name']}  ·  {p['start_date']} ~ {p['end_date']}"):
        st.write(f"**주소**: {p['address'] or '확인 필요'}")
        st.write(f"**운영시간**: {p['open_time']} ~ {p['close_time']}")
        st.write(f"**예약 여부**: {p['reservation']}")
        if p["raw_text"]:
            st.caption("원문")
            st.text(p["raw_text"])
        if st.button("수정하기", key=f"edit_{p['id']}"):
            st.session_state.editing_id = p["id"]
            st.rerun()
