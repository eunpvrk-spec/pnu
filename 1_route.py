import math
import random
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components


# ---------------------------------------------------------
# 1. 기본 페이지 설정 (부페이지에는 st.set_page_config 미사용)
# ---------------------------------------------------------
st.title("🗺️ 강의동 간 최적 이동경로")
st.caption("담당: 박하은(영어영문학과) | 부산대학교 캠퍼스 도보 경로 분석")

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 28%, #FFFDF9 100%);
        }
        h2, .stMarkdown h2 {
            font-size: 1.28rem !important;
            line-height: 1.45 !important;
            word-break: keep-all !important;
            overflow-wrap: break-word !important;
            margin-top: 0.6rem !important;
            margin-bottom: 0.75rem !important;
            color: #0F172A !important;
        }
        h3, .stMarkdown h3 {
            font-size: 1.06rem !important;
            line-height: 1.4 !important;
            word-break: keep-all !important;
            overflow-wrap: break-word !important;
            margin-bottom: 0.55rem !important;
            color: #1E293B !important;
        }
        div[data-testid="stMetric"] {
            background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 14px 16px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.82rem !important;
            color: #64748B !important;
            margin-bottom: 4px !important;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.32rem !important;
            font-weight: 700 !important;
            color: #0F172A !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# 2. 캠퍼스 기준 데이터 (건물 번호 · 컨디션 · 쪽지 TMI · 구간 박수 멘트)
# ---------------------------------------------------------
BUILDING_NUMBER_MAP = {
    # 1구역
    "효원문화회관": 101,
    "제9공학관(기전관)": 102,
    "제8공학관(항공관)": 103,
    "제3공학관(융합기계관)": 104,
    "제12공학관": 105,
    "IT관": 106,
    # 2구역
    "제10공학관(특성화공학관)": 204,
    "제11공학관(조선해양공학관)": 205,
    "제6공학관(컴퓨터공학관)": 206,
    "언어교육원": 210,
    # 3구역
    "정보화교육관": 302,
    "제2물리관": 304,
    "제1물리관": 305,
    "인문관": 307,
    "기계관": 310,
    # 4구역
    "성학관": 402,
    "사회관": 403,
    "제1사범관": 405,
    "생물관": 408,
    "지구관": 409,
    "제5공학관(유기소재관)": 411,
    "제7공학관(화공관)": 412,
    "제2공학관(재료관)": 413,
    "10.16기념관": 416,
    "정학관": 417,
    "건설관": 418,
    # 5구역
    "경영관": 501,
    "경제통상관": 502,
    "테니스장": 504,
    "간이체육관": 505,
    "인덕관": 507,
    "약학관": 509,
    "첨단과학관": 511,
    # 6구역
    "법학관": 601,
    "제2법학관": 602,
    "화학관": 604,
    "생활과학관 강의동": 606,
    "예술관": 608,
    # 7구역
    "대운동장": 701,
    "학생회관": 702,
    "음악관": 703,
    "경암체육관": 704,
    "조형관": 705,
    "미술관": 706,
    "조소실": 707,
    "제2사범관": 709,
}

CONDITION_SPEED_MULTIPLIER = {
    "🚶 보통 걸음 (기본)": 1.0,
    "⚡ 지각 직전 급행 걸음 (빠름)": 1.25,
    "🎒 무거운 가방·짐 많음 (천천히)": 0.85,
}

MILESTONE_MESSAGES = {
    10: {
        "badge": "🌱 첫 10장 돌파!",
        "title": "쪽지 10개 수집 축하해!",
        "message": (
            "벌써 쪽지 10장이나 모았네! 캠퍼스 산책길의 숨은 이야기가 슬슬 보이기 시작했어. "
            "산지니가 먼저 <b>짝짝짝</b> 박수 쳐줄게!"
        ),
    },
    15: {
        "badge": "🚶‍♂️ 캠퍼스 산책러 입문!",
        "title": "쪽지 15개 수집 달성!",
        "message": (
            "15개 달성! 이젠 구역 간 이동 길목도 꽤 익숙해졌지? "
            "틈새 공강 시간도 알차게 쓰고 있구나, 멋져!"
        ),
    },
    20: {
        "badge": "🧭 구역 탐험가 등극!",
        "title": "쪽지 20개 수집 돌파!",
        "message": (
            "20장 돌파라니 대단해! 건물 번호와 위치 감각이 쑥쑥 자라고 있어. "
            "다음 쪽지에는 또 어떤 이야기가 숨어 있을까?"
        ),
    },
    25: {
        "badge": "🎯 도감 절반 돌파!",
        "title": "쪽지 25개 절반 정복!",
        "message": (
            "딱 절반인 25개를 모았어! 여기까지 온 것만으로도 정말 잘했어. "
            "산지니가 두 손 모아 힘껏 박수 쳐줄게!"
        ),
    },
    30: {
        "badge": "🔥 쪽지 헌터 본능 발동!",
        "title": "쪽지 30개 수집 달성!",
        "message": (
            "30개 달성! 이제 캠퍼스 구석구석을 꿰뚫어 보는 수준인데? "
            "남은 쪽지들도 금방 채울 수 있을 것 같아!"
        ),
    },
    35: {
        "badge": "⭐ 캠퍼스 고수 인증!",
        "title": "쪽지 35개 수집 돌파!",
        "message": (
            "벌써 35장이나 모았어! 연강 이동과 쪽지 수집을 동시에 해내는 모습, "
            "완전 캠퍼스 에이스야!"
        ),
    },
    40: {
        "badge": "🏆 완주 카운트다운!",
        "title": "쪽지 40개 수집 돌파!",
        "message": (
            "40개 돌파! 이제 얼마 안 남았어! 마지막 조각까지 산지니랑 "
            "끝까지 함께 달려보자, <b>짝짝짝</b>!"
        ),
    },
    46: {
        "badge": "👑 캠퍼스 마스터 완성!",
        "title": "쪽지 46개 전부 정복!",
        "message": (
            "46개 전부 모았어!! 부산대 캠퍼스 쪽지 도감 완전 정복이야! "
            "산지니가 진심을 담아 <b>짝짝짝짝</b> 열렬히 박수 쳐줄게!"
        ),
    },
}

MILESTONE_STEPS = [10, 15, 20, 25, 30, 35, 40, 46]

BUILDING_TRIVIA_MAP = {
    "효원문화회관": {
        "tag": "정문 쇼핑·문화 복합공간",
        "story": (
            "2009년 2월 준공된 캠퍼스 입구 대표 복합문화·쇼핑 공간이에요! "
            "서점과 아울렛, 문화공간이 한곳에 모여 있어서 등·하교길에 "
            "가볍게 들르기 딱 좋은 1구역의 두근두근 시작점입니다."
        ),
    },
    "인문관": {
        "tag": "한국 초기 모더니즘 건축 · 등록문화유산",
        "story": (
            "필로티 구조와 반달 모양 조형 덕분에 멀리서 보면 푸른 바다를 향해 "
            "나아가는 여객선처럼 보이는 멋스러운 건물이에요. 한국 초기 모더니즘 "
            "건축의 대표작으로 꼽히며 2014년 등록문화유산이 되었답니다."
        ),
    },
    "10.16기념관": {
        "tag": "부마민주항쟁의 발자취 · 공연공간",
        "story": (
            "1950년대 효원회관(구 대학극장)을 새롭게 가꾸어 2005년 10.16민주항쟁의 "
            "역사와 정신을 기리기 위해 문을 연 아늑한 문화공간이에요. "
            "학기 중에 다양한 공연과 문화 행사가 열려 캠퍼스에 활기를 더해줍니다."
        ),
    },
    "경암체육관": {
        "tag": "금정산 자락 복합스포츠시설",
        "story": (
            "2009년 캠퍼스 서쪽 고지대에 자리 잡은 지상 5층 규모의 스포츠·연구 "
            "공간이에요. 언덕 위쪽에 있어서 이곳에서 내려다보는 캠퍼스 풍경이 "
            "한눈에 들어오는 시원한 매력이 있습니다."
        ),
    },
    "학생회관": {
        "tag": "동아리·학생자치·식당 거점",
        "story": (
            "동아리 방과 학생자치 공간, 식당과 휴식 공간이 모여 있는 학생들의 "
            "소중한 아지트 같은 곳이에요. 공강 시간마다 친구들과 모여 밥을 먹고 "
            "쉬어가는 캠퍼스 일상의 중심입니다."
        ),
    },
    "대운동장": {
        "tag": "대규모 체육·행사 공간",
        "story": (
            "각종 체육대회와 야외 행사가 펼쳐지는 탁 트인 캠퍼스의 넓은 마당이에요. "
            "바람을 맞으며 걷거나 행사 분위기를 느끼기에 아주 좋은 공간입니다."
        ),
    },
    "경영관": {
        "tag": "상학·경영 교육 거점",
        "story": (
            "경영학 강의와 발표, 세미나가 이어지는 5구역의 대표 강의동이에요. "
            "바로 옆 경제통상관과 함께 상경계열 캠퍼스 라이프가 펼쳐지는 곳입니다."
        ),
    },
    "경제통상관": {
        "tag": "경제·통상 전공 공간",
        "story": (
            "경제와 무역·통상 이야기를 나누는 5구역의 주요 수업 공간이에요. "
            "중상단 권역에 자리해 캠퍼스의 활기찬 발걸음이 모이는 곳입니다."
        ),
    },
    "법학관": {
        "tag": "법학 교육·연구 거점",
        "story": (
            "서북측 고지대(6구역)에 자리 잡은 법학 교육 공간이에요. "
            "제2법학관과 나란히 있어 아래쪽에서 올라갈 때 살짝 숨이 차지만 "
            "도착하면 차분하고 단단한 분위기가 반겨줍니다."
        ),
    },
}

ZONE_HINTS = {
    "1구역": "정문과 가까운 동남측 저지대 권역이라 첫걸음을 떼기에 비교적 발걸음이 가벼운 편이에요.",
    "2구역": "1구역과 3구역을 이어주는 길목으로, 캠퍼스 안쪽으로 깊숙이 들어가는 설렘이 느껴지는 권역이에요.",
    "3구역": "인문관·물리관·기계관 등이 모인 캠퍼스 중앙 권역으로, 여러 방향의 길들이 만나는 중심지예요.",
    "4구역": "10.16기념관과 사범관·사회관·자연대 건물들이 모여 있어 캠퍼스의 다채로운 색깔을 만날 수 있는 곳이에요.",
    "5구역": "경영관·경제통상관·약학관·첨단과학관 등이 자리한 중상단 권역으로, 살짝 오르막 기운이 감도는 곳이에요.",
    "6구역": "법학관·화학관·예술관 등이 있는 서북측 고지대 권역으로, 한 걸음씩 올라갈수록 시야가 넓어져요.",
    "7구역": "학생회관·대운동장·경암체육관·미술관·음악관 등이 자리한 서측 상단 권역으로, 캠퍼스 꼭대기 근처의 특별한 풍경을 품고 있어요.",
}


# ---------------------------------------------------------
# 3. 도우미 함수들 (산지니 표정 & 박수 · 방향 · 시간 · 지도)
# ---------------------------------------------------------
def build_sanjini_svg(size: int = 72, mood: str = "cheer") -> str:
    """상태(cheer: 안정, caution: 주의, rush: 위기, clap: 박수)에 맞춘 산지니 SVG."""
    if mood == "rush":
        cheek_fill = "#F87171"
        brow_left = "M 31.5 26 L 41.5 29.5"
        brow_right = "M 64.5 26 L 54.5 29.5"
        eyes_svg = (
            '<circle cx="37" cy="38.5" r="8.4" fill="#FFFFFF"/>'
            '<circle cx="59" cy="38.5" r="8.4" fill="#FFFFFF"/>'
            '<circle cx="37.5" cy="39" r="3.6" fill="#0F172A"/>'
            '<circle cx="58.5" cy="39" r="3.6" fill="#0F172A"/>'
            '<circle cx="38.6" cy="37.7" r="1.4" fill="#FFFFFF"/>'
            '<circle cx="59.6" cy="37.7" r="1.4" fill="#FFFFFF"/>'
        )
        sweat_svg = (
            '<path d="M74 22 C74 22, 78 27.5, 78 30.5 C78 32.8, 76.2 34.5, 74 34.5 '
            'C71.8 34.5, 70 32.8, 70 30.5 C70 27.5, 74 22, 74 22 Z" fill="#38BDF8" stroke="#0284C7" stroke-width="1.3"/>'
        )
        beak_line = '<path d="M44 47.5 Q48 45 52 47.5" stroke="#991B1B" stroke-width="1.8" stroke-linecap="round" fill="none"/>'
        arms_svg = (
            '<path d="M27 56 C18 56, 15 65, 23 69 C27 71, 30 68, 31 64" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M68 55 C78 49, 83 39, 77 35 C73 33, 69 39, 65 45" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        clap_sparkles = ""
    elif mood == "caution":
        cheek_fill = "#FBBF24"
        brow_left = "M 32 27.5 Q 37 26.5 41.5 28.5"
        brow_right = "M 54.5 28.5 Q 59 26.5 64 27.5"
        eyes_svg = (
            '<circle cx="37" cy="38" r="8.2" fill="#FFFFFF"/>'
            '<circle cx="59" cy="38" r="8.2" fill="#FFFFFF"/>'
            '<circle cx="38" cy="38.5" r="4.6" fill="#0F172A"/>'
            '<circle cx="58" cy="38.5" r="4.6" fill="#0F172A"/>'
            '<circle cx="39.5" cy="36.8" r="1.7" fill="#FFFFFF"/>'
            '<circle cx="59.5" cy="36.8" r="1.7" fill="#FFFFFF"/>'
        )
        sweat_svg = ""
        beak_line = '<path d="M43.5 46.8 L52.5 46.8" stroke="#92400E" stroke-width="1.7" stroke-linecap="round" fill="none"/>'
        arms_svg = (
            '<path d="M27 56 C18 56, 15 65, 23 69 C27 71, 30 68, 31 64" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M68 55 C78 49, 83 39, 77 35 C73 33, 69 39, 65 45" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        clap_sparkles = ""
    elif mood == "clap":
        cheek_fill = "#FB7185"
        brow_left = "M 32 27 Q 37 24.5 41.5 27"
        brow_right = "M 54.5 27 Q 59 24.5 64 27"
        eyes_svg = (
            '<circle cx="37" cy="38" r="8.2" fill="#FFFFFF"/>'
            '<circle cx="59" cy="38" r="8.2" fill="#FFFFFF"/>'
            '<path d="M32.5 38.5 Q37 33 41.5 38.5" stroke="#0F172A" stroke-width="3.2" stroke-linecap="round" fill="none"/>'
            '<path d="M54.5 38.5 Q59 33 63.5 38.5" stroke="#0F172A" stroke-width="3.2" stroke-linecap="round" fill="none"/>'
            '<circle cx="39.5" cy="36" r="1.5" fill="#FFFFFF"/>'
            '<circle cx="59.5" cy="36" r="1.5" fill="#FFFFFF"/>'
        )
        sweat_svg = ""
        beak_line = '<path d="M43.5 46.5 Q48 49.8 52.5 46.5" stroke="#92400E" stroke-width="1.8" stroke-linecap="round" fill="none"/>'
        arms_svg = (
            '<path d="M27 56 C16 52, 14 40, 22 37 C26 36, 29 42, 31 50" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M69 56 C80 52, 82 40, 74 37 C70 36, 67 42, 65 50" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        clap_sparkles = (
            '<path d="M12 31 L17 34 M11 38 L17 38 M14 45 L18 42" stroke="#F59E0B" stroke-width="2.5" stroke-linecap="round"/>'
            '<path d="M84 31 L79 34 M85 38 L79 38 M82 45 L78 42" stroke="#F59E0B" stroke-width="2.5" stroke-linecap="round"/>'
            '<polygon points="15,18 17,23 22,23 18,26 19,31 15,28 11,31 12,26 8,23 13,23" fill="#FACC15"/>'
            '<polygon points="81,18 83,23 88,23 84,26 85,31 81,28 77,31 78,26 74,23 79,23" fill="#EC4899"/>'
        )
    else:
        cheek_fill = "#FB7185"
        brow_left = "M 32 27.5 Q 37 25.2 41.5 27.5"
        brow_right = "M 54.5 27.5 Q 59 25.2 64 27.5"
        eyes_svg = (
            '<circle cx="37" cy="38" r="8.2" fill="#FFFFFF"/>'
            '<circle cx="59" cy="38" r="8.2" fill="#FFFFFF"/>'
            '<path d="M32.5 38.5 Q37 33.5 41.5 38.5" stroke="#0F172A" stroke-width="3.2" stroke-linecap="round" fill="none"/>'
            '<path d="M54.5 38.5 Q59 33.5 63.5 38.5" stroke="#0F172A" stroke-width="3.2" stroke-linecap="round" fill="none"/>'
            '<circle cx="39.5" cy="36.2" r="1.5" fill="#FFFFFF"/>'
            '<circle cx="59.5" cy="36.2" r="1.5" fill="#FFFFFF"/>'
        )
        sweat_svg = ""
        beak_line = '<path d="M43.5 46.5 Q48 49.5 52.5 46.5" stroke="#92400E" stroke-width="1.7" stroke-linecap="round" fill="none"/>'
        arms_svg = (
            '<path d="M27 56 C18 56, 15 65, 23 69 C27 71, 30 68, 31 64" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M68 55 C78 49, 83 39, 77 35 C73 33, 69 39, 65 45" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        clap_sparkles = ""

    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 96 96" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">'
        f'<ellipse cx="48" cy="64" rx="20" ry="18" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5"/>'
        f'<path d="M36 56 L40 60 L44 56 L48 60 L52 56 L56 60 L60 56 C61 69, 55 77, 48 77 C41 77, 35 69, 36 56 Z" fill="#FFFFFF"/>'
        f'<ellipse cx="40" cy="83" rx="6.5" ry="4" fill="#FACC15" stroke="#CA8A04" stroke-width="1.8"/>'
        f'<circle cx="35.5" cy="84.5" r="2.2" fill="#FACC15" stroke="#CA8A04" stroke-width="1.5"/>'
        f'<circle cx="40" cy="85.5" r="2.2" fill="#FACC15" stroke="#CA8A04" stroke-width="1.5"/>'
        f'<circle cx="44.5" cy="84.5" r="2.2" fill="#FACC15" stroke="#CA8A04" stroke-width="1.5"/>'
        f'<ellipse cx="56" cy="83" rx="6.5" ry="4" fill="#FACC15" stroke="#CA8A04" stroke-width="1.8"/>'
        f'<circle cx="51.5" cy="84.5" r="2.2" fill="#FACC15" stroke="#CA8A04" stroke-width="1.5"/>'
        f'<circle cx="56" cy="85.5" r="2.2" fill="#FACC15" stroke="#CA8A04" stroke-width="1.5"/>'
        f'<circle cx="60.5" cy="84.5" r="2.2" fill="#FACC15" stroke="#CA8A04" stroke-width="1.5"/>'
        f'<path d="M36 18 L34 9 L45 14 L54 7 L56 17 L66 15 L60 24 Z" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<circle cx="48" cy="39" r="24" fill="#3B82F6" stroke="#2563EB" stroke-width="2.5"/>'
        f'<path d="{brow_left}" stroke="#1E3A8A" stroke-width="2.4" stroke-linecap="round"/>'
        f'<path d="{brow_right}" stroke="#1E3A8A" stroke-width="2.4" stroke-linecap="round"/>'
        f'{eyes_svg}'
        f'<ellipse cx="28.5" cy="46.5" rx="4.6" ry="3.2" fill="{cheek_fill}" opacity="0.82"/>'
        f'<ellipse cx="67.5" cy="46.5" rx="4.6" ry="3.2" fill="{cheek_fill}" opacity="0.82"/>'
        f'<path d="M41 43 Q48 39 55 43 Q53 51 48 52 Q43 51 41 43 Z" fill="#FACC15" stroke="#CA8A04" stroke-width="1.8" stroke-linejoin="round"/>'
        f'{beak_line}'
        f'{arms_svg}'
        f'{sweat_svg}'
        f'{clap_sparkles}'
        f'</svg>'
    )


def calc_direction(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[str, float]:
    """출발 좌표에서 도착 좌표까지의 방위각과 8방위를 계산합니다."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlon = math.radians(lon2 - lon1)
    y = math.sin(dlon) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlon)
    bearing = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0

    directions = [
        "북쪽 (↑)",
        "북동쪽 (↗)",
        "동쪽 (→)",
        "남동쪽 (↘)",
        "남쪽 (↓)",
        "남서쪽 (↙)",
        "서쪽 (←)",
        "북서쪽 (↖)",
    ]
    idx = int(((bearing + 22.5) % 360.0) // 45.0)
    return directions[idx], round(bearing, 1)


def adjust_walk_time(base_min: int, speed_mult: float) -> int:
    """컨디션 배율을 반영한 도보 시간을 계산합니다."""
    return max(1, int(round(base_min / speed_mult)))


def get_bungeoppang_quest(spare_after_target: int, short_min: int, break_time: int) -> str:
    """여유 시간에 맞춘 붕어빵·간식 퀘스트 문구를 만듭니다."""
    if short_min > break_time:
        return (
            "🥟 <b>붕어빵 퀘스트 [보류]:</b> 지금은 붕어빵보다 출석이 먼저예요! "
            "간식은 다음 공강으로 미루고 직행 동선에 집중해 주세요."
        )
    if spare_after_target >= 12:
        return (
            f"🥐 <b>붕어빵 퀘스트 [여유 만땅!]:</b> 목표 도착 시각보다 <b>{spare_after_target}분</b>이나 일찍 도착할 수 있어요! "
            "가는 길에 따뜻한 붕어빵이나 음료 한 잔을 즐겨도 든든합니다."
        )
    if spare_after_target >= 4:
        return (
            f"☕ <b>붕어빵 퀘스트 [스피드 간식 가능]:</b> 약 <b>{spare_after_target}분</b>의 여유가 있으니 "
            "테이크아웃 간식을 빠르게 챙겨 강의실로 향해 보세요."
        )
    return (
        "🎯 <b>붕어빵 퀘스트 [출석 집중]:</b> 출석 목표 시각에 딱 맞춰 도착하는 코스예요! "
        "잠시 멈추지 않고 바로 강의실 자리로 직행해 봅시다."
    )


def get_building_trivia(b_name: str, zone: str) -> tuple[str, str]:
    """건물 쪽지 태그와 설명 문구를 반환합니다."""
    if b_name in BUILDING_TRIVIA_MAP:
        item = BUILDING_TRIVIA_MAP[b_name]
        return item["tag"], item["story"]
    zone_clean = str(zone).strip()
    hint = ZONE_HINTS.get(
        zone_clean,
        "부산대학교 부산캠퍼스 곳곳에 숨어 있는 소중한 강의와 추억의 공간이에요.",
    )
    return f"{zone_clean} 캠퍼스 쪽지", f"<b>{b_name}</b>은(는) {hint}"


@st.dialog("💌 산지니가 전하는 선물 쪽지")
def show_gift_note_popup(
    b_name: str,
    zone: str,
    lat: float,
    lon: float,
    total_buildings: int,
    role_badge: str = "🎁 캠퍼스 선물",
) -> None:
    """건물 쪽지를 보여주고, 새 구간(10/15/20/25/30/35/40/46) 도달 시 박수 산지니 축하를 함께 띄웁니다."""
    if "opened_notes" not in st.session_state:
        st.session_state.opened_notes = []
    if "total_note_draws" not in st.session_state:
        st.session_state.total_note_draws = 0
    if "celebrated_milestones" not in st.session_state:
        st.session_state.celebrated_milestones = []

    st.session_state.total_note_draws += 1
    is_new = b_name not in st.session_state.opened_notes
    if is_new:
        st.session_state.opened_notes.append(b_name)

    collected_now = len(st.session_state.opened_notes)
    draws_now = st.session_state.total_note_draws

    reached_step = None
    if is_new:
        for step in MILESTONE_STEPS:
            if collected_now >= step and step not in st.session_state.celebrated_milestones:
                st.session_state.celebrated_milestones.append(step)
                reached_step = step
                break

    if reached_step is not None:
        st.balloons()

    tag, story = get_building_trivia(b_name, zone)
    new_badge = "✨ 새 건물 도감 등록!" if is_new else "📌 이미 도감에 수집된 건물"
    st.caption(f"{new_badge}  |  도감 수집: **{collected_now} / {total_buildings}개** (총 {draws_now}회 열람)")

    milestone_block = ""
    if reached_step is not None:
        m_info = MILESTONE_MESSAGES.get(
            reached_step,
            {
                "badge": f"👏 {reached_step}개 달성!",
                "title": f"쪽지 {reached_step}개 수집 축하해!",
                "message": "산지니가 힘껏 박수 쳐줄게!",
            },
        )
        milestone_block = (
            '<div style="background:linear-gradient(120deg, #FEF08A 0%, #FBCFE8 55%, #BAE6FD 100%); '
            'border:2px solid #F59E0B; border-radius:16px; padding:14px 16px; margin-bottom:14px;">'
            '<div style="display:flex; align-items:center; gap:12px;">'
            f'{build_sanjini_svg(84, "clap")}'
            '<div>'
            f'<span style="display:inline-block; background:#DB2777; color:#FFFFFF; font-size:0.75rem; '
            f'font-weight:800; padding:2px 9px; border-radius:999px; margin-bottom:4px;">{m_info["badge"]}</span>'
            f'<div style="font-size:1.05rem; font-weight:900; color:#0F172A; margin-bottom:3px;">{m_info["title"]}</div>'
            f'<div style="font-size:0.9rem; line-height:1.55; color:#1E293B;">{m_info["message"]}</div>'
            '</div>'
            '</div>'
            '</div>'
        )

    card_html = (
        '<div style="background:linear-gradient(160deg, #FFFDF7 0%, #FFF7ED 100%); '
        'border:2px solid #F59E0B; border-radius:18px; padding:20px 22px; '
        'margin-top:10px; margin-bottom:12px; box-shadow:0 10px 24px rgba(180,83,9,0.14); color:#3F2E21;">'
        '<div style="display:flex; justify-content:space-between; align-items:center; gap:8px; '
        'border-bottom:1.5px dashed #F59E0B; padding-bottom:8px; margin-bottom:12px; '
        'font-size:0.85rem; font-weight:700; color:#B45309;">'
        f'<span>{role_badge}</span><span>🏷️ {tag}</span>'
        '</div>'
        '<div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">'
        f'{build_sanjini_svg(48, "clap" if reached_step is not None else "cheer")}'
        '<div>'
        f'<div style="font-size:1.3rem; font-weight:800; color:#1E293B;">📌 {b_name}</div>'
        f'<div style="font-size:0.84rem; color:#92400E; font-weight:700;">📍 {zone}</div>'
        '</div>'
        '</div>'
        f'<div style="font-size:0.98rem; line-height:1.72; color:#292524; margin:10px 0 14px 0;">{story}</div>'
        f'{milestone_block}'
        '<div style="font-size:0.83rem; line-height:1.55; color:#78716C; '
        'background:rgba(255,255,255,0.88); padding:9px 12px; border-radius:10px; border:1px solid #FDE68A;">'
        f'🧭 <b>좌표 메모:</b> 위도 <code>{lat:.6f}</code>, 경도 <code>{lon:.6f}</code><br>'
        '✨ 산지니가 응원해요! 오늘 이동도 안전하고 즐겁게 다녀오세요!'
        '</div>'
        '</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)

    if st.button("쪽지 닫기", use_container_width=True):
        st.rerun()


def build_detailed_map_html(
    s_name: str,
    s_zone: str,
    s_lat: float,
    s_lon: float,
    e_name: str,
    e_zone: str,
    e_lat: float,
    e_lon: float,
    dir_label: str,
    short_min: int,
    short_dist: int,
    easy_min: int,
    easy_dist: int,
) -> str:
    """고정핀 마커와 지도 전환 기능이 있는 Leaflet HTML을 만듭니다."""
    mid_lat = (s_lat + e_lat) / 2.0
    mid_lon = (s_lon + e_lon) / 2.0
    d_lat = e_lat - s_lat
    d_lon = e_lon - s_lon
    perp_lat = mid_lat + (-d_lon) * 0.22
    perp_lon = mid_lon + (d_lat) * 0.22

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
      <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
      <style>
        html, body, #map {{
          height: 100%;
          width: 100%;
          margin: 0;
          padding: 0;
          border-radius: 14px;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}
      </style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        var map = L.map('map').setView([{mid_lat}, {mid_lon}], 16);

        var streetLayer = L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          maxZoom: 19,
          attribution: '&copy; OpenStreetMap'
        }});

        var satelliteLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
          maxZoom: 19,
          attribution: '&copy; Esri'
        }});

        streetLayer.addTo(map);
        L.control.layers({{ "🗺️ 상세 도로/건물 지도": streetLayer, "🛰️ 위성 지도": satelliteLayer }}).addTo(map);

        var startPt = [{s_lat}, {s_lon}];
        var endPt = [{e_lat}, {e_lon}];
        var detourPt = [{perp_lat}, {perp_lon}];

        var shortLine = L.polyline([startPt, endPt], {{
          color: '#2563EB',
          weight: 5,
          opacity: 0.9
        }}).addTo(map);
        shortLine.bindPopup("<b>🏃 최단 경로</b><br>소요: {short_min}분 | 거리: {short_dist}m | 방향: {dir_label}");

        var easyLine = L.polyline([startPt, detourPt, endPt], {{
          color: '#38BDF8',
          weight: 4,
          dashArray: '7, 7',
          opacity: 0.92
        }}).addTo(map);
        easyLine.bindPopup("<b>🚶 완만 우회 경로(참고)</b><br>소요: {easy_min}분 | 거리: {easy_dist}m");

        var startPinIcon = L.divIcon({{
          html: '<div style="display:inline-flex; align-items:center; gap:5px; padding:5px 10px; border-radius:999px; font-size:12px; font-weight:700; white-space:nowrap; box-shadow:0 4px 12px rgba(15,23,42,0.22); border:2px solid #FFFFFF; transform:translate(-50%,-100%); background:#2563EB; color:#FFFFFF;"><span style="font-size:14px; line-height:1;">📌</span><span>{s_name}</span></div>',
          iconSize: [0, 0],
          iconAnchor: [0, 0]
        }});

        var endPinIcon = L.divIcon({{
          html: '<div style="display:inline-flex; align-items:center; gap:5px; padding:5px 10px; border-radius:999px; font-size:12px; font-weight:700; white-space:nowrap; box-shadow:0 4px 12px rgba(15,23,42,0.22); border:2px solid #FFFFFF; transform:translate(-50%,-100%); background:#E11D48; color:#FFFFFF;"><span style="font-size:14px; line-height:1;">📌</span><span>{e_name}</span></div>',
          iconSize: [0, 0],
          iconAnchor: [0, 0]
        }});

        var startMarker = L.marker(startPt, {{ icon: startPinIcon }}).addTo(map);
        startMarker.bindPopup("<b>📌 {s_name}</b> (출발)<br>구역: {s_zone}");

        var endMarker = L.marker(endPt, {{ icon: endPinIcon }}).addTo(map);
        endMarker.bindPopup("<b>📌 {e_name}</b> (도착)<br>구역: {e_zone}");

        var bounds = L.latLngBounds([startPt, endPt]);
        map.fitBounds(bounds, {{ padding: [55, 55] }});

        var legend = L.control({{ position: 'bottomleft' }});
        legend.onAdd = function (map) {{
          var div = L.DomUtil.create('div');
          div.style.cssText = 'background:rgba(255,255,255,0.96); padding:10px 13px; border-radius:10px; box-shadow:0 3px 10px rgba(0,0,0,0.14); font-size:12px; line-height:1.55; color:#1E293B;';
          div.innerHTML =
            '<b>경로 안내 ({dir_label})</b><br>' +
            '📌 {s_name} &nbsp;/&nbsp; 📌 {e_name}<br>' +
            '<span style="color:#2563EB;font-weight:bold;">━━</span> 최단 경로 ({short_min}분, {short_dist}m)<br>' +
            '<span style="color:#38BDF8;font-weight:bold;">┄┄</span> 완만 우회 경로 ({easy_min}분, {easy_dist}m)';
          return div;
        }};
        legend.addTo(map);
      </script>
    </body>
    </html>
    """


def build_comparison_figure(
    chart_style: str,
    start_b: str,
    s_lat: float,
    s_lon: float,
    speed_mult: float,
    loc_df: pd.DataFrame,
    routes_df: pd.DataFrame,
) -> go.Figure:
    """선택한 스타일(수평 갭 · 수평 막대 · 구역 레이더)에 맞춰 그래프를 그립니다."""
    key_targets = [
        "인문관", "제1사범관", "사회관", "경영관",
        "경제통상관", "제6공학관(컴퓨터공학관)", "법학관", "학생회관", "경암체육관"
    ]
    target_list = [b for b in key_targets if b != start_b][:8]
    sub_routes = routes_df[
        (routes_df["start_building"] == start_b) & (routes_df["end_building"].isin(target_list))
    ]

    gap_rows = []
    for b_target in target_list:
        b_pair = sub_routes[sub_routes["end_building"] == b_target]
        if b_pair.empty:
            continue
        s_rec = b_pair[b_pair["route_type"].str.contains("최단")].iloc[0]
        e_rec = b_pair[b_pair["route_type"].str.contains("완만")].iloc[0]

        s_t = adjust_walk_time(int(s_rec["walk_time_min"]), speed_mult)
        e_t = adjust_walk_time(int(e_rec["walk_time_min"]), speed_mult)
        t_row = loc_df[loc_df["building_name"] == b_target].iloc[0]
        b_dir, _ = calc_direction(s_lat, s_lon, float(t_row["lat"]), float(t_row["lon"]))

        gap_rows.append(
            {
                "end_building": b_target,
                "short_min": s_t,
                "easy_min": e_t,
                "diff_min": max(0, e_t - s_t),
                "zone_move": str(s_rec["zone_move"]),
                "direction": b_dir,
                "distance_m": int(s_rec["distance_m"]),
                "slope_level": str(s_rec["slope_level"]),
            }
        )

    gap_df = pd.DataFrame(gap_rows)
    horiz_df = gap_df.iloc[::-1].reset_index(drop=True)
    fig = go.Figure()

    if chart_style == "↔️ 수평 시간 갭 차트":
        for r in horiz_df.itertuples(index=False):
            fig.add_trace(
                go.Scatter(
                    x=[r.short_min, r.easy_min],
                    y=[r.end_building, r.end_building],
                    mode="lines",
                    line=dict(color="#CBD5E1", width=5),
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

        fig.add_trace(
            go.Scatter(
                x=horiz_df["short_min"],
                y=horiz_df["end_building"],
                mode="markers+text",
                name="최단 경로 (계단·지름길)",
                text=[f"{v}분" for v in horiz_df["short_min"]],
                textposition="middle left",
                textfont=dict(color="#1E3A8A", size=12),
                marker=dict(size=15, color="#2563EB", line=dict(width=2.5, color="#FFFFFF")),
                customdata=horiz_df[["zone_move", "direction", "distance_m", "slope_level", "diff_min"]],
                hovertemplate=(
                    "<b>%{y}</b> (최단 경로)<br>"
                    "소요 시간: <b>%{x}분</b> (완만 대비 +%{customdata[4]}분)<br>"
                    "방향: %{customdata[1]} | 권역: %{customdata[0]}<br>"
                    "거리: %{customdata[2]}m | 경사: %{customdata[3]}<extra></extra>"
                ),
            )
        )

        fig.add_trace(
            go.Scatter(
                x=horiz_df["easy_min"],
                y=horiz_df["end_building"],
                mode="markers+text",
                name="완만 우회 경로 (순환도로·큰길)",
                text=[
                    f"{v}분 (+{d}분)" if d > 0 else f"{v}분"
                    for v, d in zip(horiz_df["easy_min"], horiz_df["diff_min"])
                ],
                textposition="middle right",
                textfont=dict(color="#0369A1", size=12),
                marker=dict(size=15, color="#38BDF8", line=dict(width=2.5, color="#FFFFFF")),
                customdata=horiz_df[["zone_move", "direction", "distance_m", "slope_level", "diff_min"]],
                hovertemplate=(
                    "<b>%{y}</b> (완만 우회)<br>"
                    "소요 시간: <b>%{x}분</b> (최단 대비 +%{customdata[4]}분)<br>"
                    "방향: %{customdata[1]} | 권역: %{customdata[0]}<br>"
                    "거리: %{customdata[2]}m | 경사: %{customdata[3]}<extra></extra>"
                ),
            )
        )

        max_x = max(int(horiz_df["easy_min"].max()), 10) + 5
        fig.update_layout(
            title=dict(text=f"{start_b} 출발 주요 강의동 수평 시간 갭 비교", x=0.0, y=0.97),
            xaxis_title="예상 도보 시간 (분)",
            yaxis_title="",
            xaxis=dict(range=[-1.5, max_x], gridcolor="#F1F5F9", zeroline=False),
            yaxis=dict(tickfont=dict(size=12, color="#1E293B"), automargin=True),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            height=460,
            margin=dict(t=85, b=45, l=15, r=45),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.03,
                xanchor="left",
                x=0.0,
                bgcolor="rgba(255,255,255,0.8)",
            ),
            hovermode="closest",
        )
        return fig

    if chart_style == "📊 수평 막대 비교 차트":
        fig.add_trace(
            go.Bar(
                y=horiz_df["end_building"],
                x=horiz_df["short_min"],
                orientation="h",
                name="최단 경로 (계단·지름길)",
                text=[f"{v}분" for v in horiz_df["short_min"]],
                textposition="outside",
                marker=dict(color="#2563EB", cornerradius=6),
                customdata=horiz_df[["zone_move", "direction", "distance_m", "slope_level"]],
                hovertemplate=(
                    "<b>%{y}</b> (최단 경로)<br>"
                    "소요 시간: <b>%{x}분</b><br>"
                    "방향: %{customdata[1]} | 권역: %{customdata[0]}<br>"
                    "거리: %{customdata[2]}m | 경사: %{customdata[3]}<extra></extra>"
                ),
            )
        )
        fig.add_trace(
            go.Bar(
                y=horiz_df["end_building"],
                x=horiz_df["easy_min"],
                orientation="h",
                name="완만 우회 경로 (순환도로·큰길)",
                text=[f"{v}분" for v in horiz_df["easy_min"]],
                textposition="outside",
                marker=dict(color="#7DD3FC", cornerradius=6),
                customdata=horiz_df[["zone_move", "direction", "distance_m", "slope_level"]],
                hovertemplate=(
                    "<b>%{y}</b> (완만 우회)<br>"
                    "소요 시간: <b>%{x}분</b><br>"
                    "방향: %{customdata[1]} | 권역: %{customdata[0]}<br>"
                    "거리: %{customdata[2]}m | 경사: %{customdata[3]}<extra></extra>"
                ),
            )
        )

        max_x = max(int(horiz_df["easy_min"].max()), 10) + 3
        fig.update_layout(
            barmode="group",
            bargap=0.28,
            bargroupgap=0.14,
            title=dict(text=f"{start_b} 출발 주요 강의동 수평 막대 비교", x=0.0, y=0.97),
            xaxis_title="예상 도보 시간 (분)",
            yaxis_title="",
            xaxis=dict(range=[0, max_x], gridcolor="#F1F5F9", zeroline=False),
            yaxis=dict(tickfont=dict(size=12, color="#1E293B"), automargin=True),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            height=470,
            margin=dict(t=85, b=45, l=15, r=35),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.03,
                xanchor="left",
                x=0.0,
                bgcolor="rgba(255,255,255,0.8)",
            ),
        )
        return fig

    zone_labels = [f"{i}구역" for i in range(1, 8)]
    zone_short_avgs = []
    zone_easy_avgs = []
    from_start_routes = routes_df[routes_df["start_building"] == start_b].copy()
    from_start_routes["_end_zone"] = from_start_routes["end_building"].map(
        loc_df.set_index("building_name")["zone"].to_dict()
    )

    for z_name in zone_labels:
        z_sub = from_start_routes[from_start_routes["_end_zone"] == z_name]
        s_sub = z_sub[z_sub["route_type"].str.contains("최단")]
        e_sub = z_sub[z_sub["route_type"].str.contains("완만")]
        s_avg = (
            round(float(s_sub["walk_time_min"].apply(lambda t: adjust_walk_time(int(t), speed_mult)).mean()), 1)
            if not s_sub.empty
            else 0.0
        )
        e_avg = (
            round(float(e_sub["walk_time_min"].apply(lambda t: adjust_walk_time(int(t), speed_mult)).mean()), 1)
            if not e_sub.empty
            else 0.0
        )
        zone_short_avgs.append(s_avg)
        zone_easy_avgs.append(e_avg)

    closed_zones = zone_labels + [zone_labels[0]]
    fig.add_trace(
        go.Scatterpolar(
            r=zone_short_avgs + [zone_short_avgs[0]],
            theta=closed_zones,
            fill="toself",
            name="최단 경로 평균 (분)",
            line=dict(color="#2563EB", width=2.5),
            fillcolor="rgba(37, 99, 235, 0.22)",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=zone_easy_avgs + [zone_easy_avgs[0]],
            theta=closed_zones,
            fill="toself",
            name="완만 우회 평균 (분)",
            line=dict(color="#0EA5E9", width=2.5, dash="dash"),
            fillcolor="rgba(14, 165, 233, 0.14)",
        )
    )
    fig.update_layout(
        title=dict(text=f"{start_b} 출발 캠퍼스 1~7구역 평균 소요 시간 레이더", x=0.0, y=0.97),
        polar=dict(radialaxis=dict(visible=True, ticksuffix="분", gridcolor="#E2E8F0")),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=450,
        margin=dict(t=85, b=35, l=35, r=35),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(255,255,255,0.8)",
        ),
    )
    return fig


# ---------------------------------------------------------
# 4. CSV 데이터 불러오기 및 정렬 (1~7구역 -> 건물 번호 오름차순)
# ---------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

loc_df = pd.read_csv(DATA_DIR / "building_locations.csv")
routes_df = pd.read_csv(DATA_DIR / "building_routes.csv")

loc_df["_zone_rank"] = (
    loc_df["zone"].astype(str).str.extract(r"(\d+)")[0].astype(float).fillna(99)
)
loc_df["_b_num"] = loc_df["building_name"].map(BUILDING_NUMBER_MAP).fillna(9999)
loc_df = loc_df.sort_values(
    by=["_zone_rank", "_b_num", "building_name"],
    ascending=[True, True, True],
    kind="mergesort",
).reset_index(drop=True)

building_list = loc_df["building_name"].tolist()
default_start_idx = building_list.index("인문관") if "인문관" in building_list else 0

if "opened_notes" not in st.session_state:
    st.session_state.opened_notes = []
if "total_note_draws" not in st.session_state:
    st.session_state.total_note_draws = 0
if "celebrated_milestones" not in st.session_state:
    st.session_state.celebrated_milestones = []


# ---------------------------------------------------------
# 5. 산지니 안내 배너
# ---------------------------------------------------------
sanjini_banner_html = (
    '<div style="display:flex; align-items:center; gap:16px; '
    'background:linear-gradient(90deg, #EFF6FF 0%, #FEF9C3 55%, #FFF7ED 100%); '
    'border:1.5px solid #FDE68A; border-radius:18px; padding:14px 18px; '
    'margin:6px 0 14px 0; box-shadow:0 6px 16px rgba(15,23,42,0.04);">'
    f'{build_sanjini_svg(72, "cheer")}'
    '<div style="font-size:0.96rem; line-height:1.58; color:#1E293B;">'
    '<span style="display:inline-block; background:#2563EB; color:#FFFFFF; '
    'font-size:0.78rem; font-weight:700; padding:2px 10px; border-radius:999px; margin-bottom:4px;">'
    '산지니 | 부산대 캠퍼스 길잡이</span><br>'
    '올망졸망 귀여움 속 기백과 야성으로 캠퍼스를 누비는 산지니야! '
    '오늘 이동 경로와 소요 시간, 그리고 맨 아래 <b>선물 쪽지</b>까지 내가 같이 챙겨줄게!'
    '</div>'
    '</div>'
)
st.markdown(sanjini_banner_html, unsafe_allow_html=True)

st.divider()


# ---------------------------------------------------------
# 6. 경로 선택 · 컨디션 모드 · 소요 시간 비교
# ---------------------------------------------------------
st.subheader("1️⃣ 강의동 이동 경로 비교 (최단 vs 완만)")

col1, col2, col3 = st.columns([2, 2, 1.3])
with col1:
    start_b = st.selectbox("출발 강의동 선택", building_list, index=default_start_idx)
with col2:
    available_ends = [b for b in building_list if b != start_b]
    default_end_idx = available_ends.index("경영관") if "경영관" in available_ends else 0
    end_b = st.selectbox("도착 강의동 선택", available_ends, index=default_end_idx)
with col3:
    break_time = st.number_input("남은 시간 (분)", min_value=5, max_value=60, value=10, step=5)

st.write("")

cond_col1, cond_col2 = st.columns([2.5, 1.5])
with cond_col1:
    condition_mode = st.selectbox(
        "이동 컨디션 모드",
        list(CONDITION_SPEED_MULTIPLIER.keys()),
        index=0,
    )
with cond_col2:
    arrival_buffer = st.number_input(
        "출석 여유 목표 (분 전)",
        min_value=0,
        max_value=10,
        value=2,
        step=1,
    )

speed_mult = CONDITION_SPEED_MULTIPLIER[condition_mode]

start_row = loc_df[loc_df["building_name"] == start_b].iloc[0]
end_row = loc_df[loc_df["building_name"] == end_b].iloc[0]

s_lat, s_lon = float(start_row["lat"]), float(start_row["lon"])
e_lat, e_lon = float(end_row["lat"]), float(end_row["lon"])

dir_label, bearing_val = calc_direction(s_lat, s_lon, e_lat, e_lon)

pair_routes = routes_df[
    (routes_df["start_building"] == start_b) & (routes_df["end_building"] == end_b)
]
short_route = pair_routes[pair_routes["route_type"].str.contains("최단")].iloc[0]
easy_route = pair_routes[pair_routes["route_type"].str.contains("완만")].iloc[0]

short_min = adjust_walk_time(int(short_route["walk_time_min"]), speed_mult)
easy_min = adjust_walk_time(int(easy_route["walk_time_min"]), speed_mult)
effective_limit = max(1, break_time - int(arrival_buffer))

direction_html = (
    '<div style="background:linear-gradient(90deg, #EFF6FF 0%, #F0F9FF 100%); '
    'border:1px solid #BAE6FD; border-radius:12px; padding:12px 16px; '
    'margin:10px 0 16px 0; font-size:0.95rem; line-height:1.6; color:#0F172A;">'
    f'🧭 <b>이동 방향 안내:</b> <b>{start_b}</b>에서 <b>{end_b}</b>까지는 '
    f'<b>{dir_label}</b> 방면(약 {bearing_val}°)입니다. &nbsp;|&nbsp; '
    f'📍 <b>이동 권역:</b> <b>{short_route["zone_move"]}</b> &nbsp;|&nbsp; '
    f'🎯 <b>실질 제한 시간:</b> <b>{effective_limit}분</b> ({break_time}분 - 목표 {arrival_buffer}분 전)'
    '</div>'
)
st.markdown(direction_html, unsafe_allow_html=True)

c1, c2 = st.columns(2)
with c1:
    st.markdown(f"### 🏃 {short_route['route_type']}")
    m1, m2, m3 = st.columns(3)
    m1.metric("소요 시간", f"{short_min}분")
    m2.metric("이동 거리", f"{short_route['distance_m']}m")
    m3.metric("경사도", short_route["slope_level"])

with c2:
    st.markdown(f"### 🚶 {easy_route['route_type']}")
    m4, m5, m6 = st.columns(3)
    time_diff = int(easy_min - short_min)
    dist_diff = int(easy_route["distance_m"] - short_route["distance_m"])
    m4.metric("소요 시간", f"{easy_min}분", delta=f"+{time_diff}분", delta_color="inverse")
    m5.metric("이동 거리", f"{easy_route['distance_m']}m", delta=f"+{dist_diff}m", delta_color="inverse")
    m6.metric("경사도", easy_route["slope_level"])


# ---------------------------------------------------------
# 7. 상태 배지 & 붕어빵 공강 퀘스트
# ---------------------------------------------------------
if short_min > effective_limit:
    over_min = short_min - effective_limit
    box_bg, border_col, text_col, mood, badge_txt, msg_txt = (
        "#FEF2F2",
        "#DC2626",
        "#7F1D1D",
        "rush",
        "🚨 위기 상태 — 지각 위험!",
        f"산지니가 땀을 뻘뻘 흘리며 외쳐요! <b>{condition_mode}</b> 기준으로 최단 경로(<b>{short_min}분</b>)를 가도 "
        f"출석 목표 시간(<b>{effective_limit}분</b>)보다 <b>{over_min}분 부족</b>합니다. "
        f"<b>{dir_label}</b> 방향으로 바로 출발하세요!",
    )
elif easy_min <= effective_limit:
    spare_min = effective_limit - easy_min
    box_bg, border_col, text_col, mood, badge_txt, msg_txt = (
        "#ECFDF5",
        "#059669",
        "#064E3B",
        "cheer",
        "🌿 안정 상태 — 여유 도착!",
        f"산지니가 활짝 웃으며 추천해요! <b>{condition_mode}</b> 기준으로 완만 우회 경로(<b>{easy_min}분</b>)를 "
        f"이용해도 목표 시각보다 <b>{spare_min}분 여유</b>가 있습니다. <b>{dir_label}</b> 방면으로 편하게 이동해 보세요!",
    )
else:
    box_bg, border_col, text_col, mood, badge_txt, msg_txt = (
        "#FFFBEB",
        "#D97706",
        "#78350F",
        "caution",
        "⚡ 주의 상태 — 최단 경로 필수!",
        f"산지니가 진지하게 집중하며 알려줘요! 완만 우회 경로(<b>{easy_min}분</b>)는 출석 목표 시간(<b>{effective_limit}분</b>)에 빠듯합니다. "
        f"<b>{dir_label}</b> 방면 <b>최단 경로({short_min}분)</b>를 선택해 주세요!",
    )

status_html = (
    f'<div style="background-color:{box_bg}; border-left:6px solid {border_col}; color:{text_col}; '
    'border-radius:15px; padding:16px 20px; margin:14px 0 12px 0; font-size:0.97rem; line-height:1.6; '
    'box-shadow:0 3px 10px rgba(15,23,42,0.03);">'
    '<div style="display:flex; align-items:center; gap:12px;">'
    f'{build_sanjini_svg(56, mood)}'
    '<div>'
    f'<span style="font-size:1.12rem; font-weight:800; display:block; margin-bottom:4px;">{badge_txt}</span>'
    f'{msg_txt}'
    '</div>'
    '</div>'
    '</div>'
)
st.markdown(status_html, unsafe_allow_html=True)

quest_text = get_bungeoppang_quest(effective_limit - short_min, short_min, break_time)
quest_html = (
    '<div style="background:linear-gradient(90deg, #FDF4FF 0%, #FAF5FF 100%); '
    'border:1px solid #E9D5FF; border-left:5px solid #A855F7; border-radius:12px; '
    'padding:13px 16px; margin-bottom:18px; color:#581C87; font-size:0.94rem; line-height:1.55;">'
    f'{quest_text}'
    '</div>'
)
st.markdown(quest_html, unsafe_allow_html=True)


# ---------------------------------------------------------
# 8. 상세 지도 & 카카오맵·네이버지도 바로가기
# ---------------------------------------------------------
st.markdown("### 🧭 상세 캠퍼스 지도 및 길찾기 연결")

map_html = build_detailed_map_html(
    s_name=start_b,
    s_zone=str(start_row["zone"]),
    s_lat=s_lat,
    s_lon=s_lon,
    e_name=end_b,
    e_zone=str(end_row["zone"]),
    e_lat=e_lat,
    e_lon=e_lon,
    dir_label=dir_label,
    short_min=short_min,
    short_dist=int(short_route["distance_m"]),
    easy_min=easy_min,
    easy_dist=int(easy_route["distance_m"]),
)
components.html(map_html, height=420)

st.write("")

kakao_route_url = (
    f"https://map.kakao.com/link/from/{quote(f'부산대 {start_b}')},{s_lat},{s_lon}"
    f"/to/{quote(f'부산대 {end_b}')},{e_lat},{e_lon}"
)
naver_route_url = (
    f"https://map.naver.com/v5/directions/"
    f"{s_lon},{s_lat},{quote(f'부산대 {start_b}')},,/walk?"
    f"destination={e_lon},{e_lat},{quote(f'부산대 {end_b}')},,"
)

link_c1, link_c2 = st.columns(2)
with link_c1:
    st.link_button("🟡 카카오맵 길찾기", kakao_route_url, use_container_width=True)
with link_c2:
    st.link_button("🟢 네이버지도 길찾기", naver_route_url, use_container_width=True)

st.caption("※ 지도 우측 상단 아이콘으로 일반/위성 지도를 바꿀 수 있으며, 고정핀(📌)과 경로 선을 클릭하면 상세 정보가 뜹니다.")

st.divider()


# ---------------------------------------------------------
# 9. 주요 강의동 소요 시간 비교 그래프
# ---------------------------------------------------------
st.subheader(f"2️⃣ '{start_b}' 출발 주요 강의동 소요 시간 비교")

chart_style = st.radio(
    "그래프 스타일 선택",
    [
        "↔️ 수평 시간 갭 차트",
        "📊 수평 막대 비교 차트",
        "🕸️ 1~7구역 레이더 차트",
    ],
    horizontal=True,
)
st.write("")

fig = build_comparison_figure(
    chart_style=chart_style,
    start_b=start_b,
    s_lat=s_lat,
    s_lon=s_lon,
    speed_mult=speed_mult,
    loc_df=loc_df,
    routes_df=routes_df,
)
st.plotly_chart(fig, use_container_width=True)

insight_html = (
    '<div style="background:linear-gradient(90deg, #EFF6FF 0%, #F8FAFC 100%); '
    'border:1px solid #DBEAFE; border-left:5px solid #2563EB; border-radius:13px; '
    'padding:15px 18px; margin-top:12px; margin-bottom:16px; color:#1E3A8A; '
    'font-size:0.95rem; line-height:1.6;">'
    '💡 <b>데이터 분석 인사이트:</b> 동측 저지대(1·2·3구역) 이동은 짧은 편이지만, '
    '금정산 자락 서측 고지대(6·7구역 법학관·학생회관·경암체육관 등)로 향하는 오르막 구간은 '
    '경사 감속이 반영되어 소요 시간이 길어집니다. 컨디션과 공강 시간을 함께 고려해 경로를 선택해 보세요.'
    '</div>'
)
st.markdown(insight_html, unsafe_allow_html=True)


# ---------------------------------------------------------
# 10. 하단 선물 쪽지 언박싱 & 화려한 쪽지 도감
# ---------------------------------------------------------
st.divider()

opened_count = len(st.session_state.opened_notes)
total_buildings = max(1, len(building_list))
total_draws = st.session_state.total_note_draws
collect_ratio = min(1.0, opened_count / total_buildings)
collect_pct = round(collect_ratio * 100, 1)

gift_stage_html = (
    '<div style="background:linear-gradient(135deg, #FFE4E6 0%, #FEF3C7 48%, #E0F2FE 100%); '
    'border:2px solid #FBBF24; border-radius:20px; padding:22px 24px; '
    'margin-top:10px; box-shadow:0 10px 24px rgba(245,158,11,0.14);">'
    '<div style="display:flex; align-items:center; gap:16px;">'
    f'{build_sanjini_svg(66, "clap" if opened_count >= len(building_list) else "cheer")}'
    '<div style="flex:1;">'
    '<div style="display:inline-block; background:linear-gradient(90deg, #F59E0B 0%, #EC4899 100%); '
    'color:#FFFFFF; font-size:0.75rem; font-weight:800; padding:2px 10px; border-radius:999px; margin-bottom:5px;">'
    '✨ SANJINI TREASURE NOTES</div>'
    '<div style="font-size:1.16rem; font-weight:800; color:#78350F; margin-bottom:4px;">'
    '🎁 산지니의 캠퍼스 선물 쪽지 언박싱</div>'
    '<div style="font-size:0.92rem; line-height:1.58; color:#451A03;">'
    '리본을 풀면 건물 안에 숨겨진 작은 역사·캠퍼스 쪽지가 두근두근 펼쳐집니다! '
    f'<br>💎 쪽지 컬렉션 도감:</b> <b style="color:#B45309;">{opened_count} / {len(building_list)}개</b> 수집 '
    f'(<b style="color:#DB2777;">{collect_pct}%</b>) · 총 <b>{total_draws}회</b> 열람'
    '</div>'
    '</div>'
    '</div>'
    '</div>'
)
st.markdown(gift_stage_html, unsafe_allow_html=True)

st.write("")
st.progress(collect_ratio)
st.write("")

pop_c1, pop_c2, pop_c3 = st.columns([1.2, 1.2, 1.0])

with pop_c1:
    if st.button(f"🎁 '{start_b}' 선물 열기", use_container_width=True):
        st.balloons()
        show_gift_note_popup(
            start_b,
            str(start_row["zone"]),
            s_lat,
            s_lon,
            total_buildings=len(building_list),
            role_badge="🎁 출발지 선물 쪽지",
        )

with pop_c2:
    if st.button(f"🎀 '{end_b}' 선물 열기", use_container_width=True):
        st.balloons()
        show_gift_note_popup(
            end_b,
            str(end_row["zone"]),
            e_lat,
            e_lon,
            total_buildings=len(building_list),
            role_badge="🎀 도착지 선물 쪽지",
        )

with pop_c3:
    if st.button("🎲 랜덤 쪽지 뽑기", use_container_width=True):
        rand_row = loc_df.sample(1, random_state=random.randint(1, 999999)).iloc[0]
        show_gift_note_popup(
            str(rand_row["building_name"]),
            str(rand_row["zone"]),
            float(rand_row["lat"]),
            float(rand_row["lon"]),
            total_buildings=len(building_list),
            role_badge="🎲 깜짝 랜덤 쪽지",
        )

if st.session_state.opened_notes:
    st.write("")
    dex_header_html = (
        '<div style="background:linear-gradient(90deg, #FDF2F8 0%, #FFFBEB 50%, #EFF6FF 100%); '
        'border:1.5px solid #F9A8D4; border-radius:16px; padding:14px 18px; '
        'margin-bottom:8px; box-shadow:0 4px 14px rgba(219,39,119,0.08);">'
        f'<div style="font-size:1.02rem; font-weight:800; color:#831843;">'
        f'👑 산지니의 화려한 쪽지 도감 · {opened_count}개 수집 완료!</div>'
        '<div style="font-size:0.86rem; color:#9D174D; margin-top:2px;">'
        '모은 쪽지 카드를 눌러 언제든 다시 꺼내 읽을 수 있어요.</div>'
        '</div>'
    )
    st.markdown(dex_header_html, unsafe_allow_html=True)

    with st.expander(f"✨ 수집한 쪽지 {opened_count}장 펼쳐보기", expanded=True):
        grid_cols = st.columns(2)
        for idx, b_item in enumerate(st.session_state.opened_notes):
            row_match = loc_df[loc_df["building_name"] == b_item]
            if not row_match.empty:
                r_info = row_match.iloc[0]
                tag_txt, _ = get_building_trivia(b_item, str(r_info["zone"]))
                with grid_cols[idx % 2]:
                    chip_html = (
                        '<div style="background:linear-gradient(135deg, #FFFFFF 0%, #FFFBEB 100%); '
                        'border:1.5px solid #FCD34D; border-radius:14px; padding:12px 14px; '
                        'margin-bottom:6px; box-shadow:0 4px 10px rgba(245,158,11,0.09);">'
                        f'<div style="font-size:0.76rem; font-weight:700; color:#D97706;">★ #{idx + 1:02d} · {r_info["zone"]}</div>'
                        f'<div style="font-size:1rem; font-weight:800; color:#1E293B; margin:2px 0;">💌 {b_item}</div>'
                        f'<div style="font-size:0.8rem; color:#64748B;">{tag_txt}</div>'
                        '</div>'
                    )
                    st.markdown(chip_html, unsafe_allow_html=True)
                    if st.button(
                        f"💌 '{b_item}' 쪽지 다시 읽기",
                        key=f"reopen_{idx}_{b_item}",
                        use_container_width=True,
                    ):
                        show_gift_note_popup(
                            b_item,
                            str(r_info["zone"]),
                            float(r_info["lat"]),
                            float(r_info["lon"]),
                            total_buildings=len(building_list),
                            role_badge="👑 수집한 쪽지",
                        )