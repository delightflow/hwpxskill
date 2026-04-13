# hwpxskill

한글(Hancom Office) **HWPX** / **HWP** 문서를 XML 레벨에서 생성·편집·읽기·검증하는 Claude Code용 Agent Skill.

- **HWPX** (OWPML ZIP 컨테이너): 생성 / 편집 / 읽기 모두 지원
- **HWP** (OLE2 바이너리): 읽기 / 텍스트 추출 / HWPX 변환 지원

공식 정부 지원사업 신청서·사업계획서처럼 **레이아웃과 스타일이 고정된 템플릿의 빈 칸을 채우는** 기입식 워크플로우까지 커버한다.

## 설치

```bash
# 1) Claude Code skills 디렉토리로 clone
#    ~/.claude/skills/  (macOS/Linux)
#    %USERPROFILE%\.claude\skills\  (Windows)
cd ~/.claude/skills
git clone https://github.com/<your-account>/hwpxskill.git

# 2) Python 의존성
pip install lxml olefile
```

Claude Code가 `.claude/skills/hwpxskill/SKILL.md` 프론트매터를 읽어 자동으로 스킬을 등록한다.

## 주요 워크플로우

| # | 워크플로우 | 핵심 스크립트 |
|---|-----------|--------------|
| 1 | XML-first 새 문서 생성 | `scripts/build_hwpx.py` |
| 2 | 기존 문서 편집 (unpack → XML 편집 → pack) | `scripts/office/{unpack,pack}.py` |
| 3 | 텍스트 추출 (HWPX / HWP) | `scripts/text_extract.py`, `scripts/hwp_text_extract.py` |
| 4 | 검증 | `scripts/validate.py` |
| **4-B** | **기입식 템플릿 채우기** (표 셀 교체 + 본문 문단 삽입) | `scripts/fill_template.py` |
| 5 | 레퍼런스 기반 생성 (분석 → 동일 레이아웃 재현) | `scripts/analyze_template.py` |

상세 사용법은 [SKILL.md](SKILL.md)에 전부 문서화되어 있다.

## 기입식 템플릿 채우기 (4-B) 요약

정부 지원사업 양식처럼 "이 셀을 채우시오 / 이 안내 문구 뒤에 내용을 쓰시오" 형태의 HWPX 문서를 안전하게 자동으로 채운다.

```python
from fill_template import (
    parse_section, save_section,
    find_table_by_marker, get_table_cell, clear_and_set_cell,
    make_para_standalone, insert_paras_after_marker,
)

tree, root = parse_section("unpacked/Contents/section0.xml")

# 표 셀 교체
tbl = find_table_by_marker(root, "법인명")
cell = get_table_cell(tbl, row=12, col=1)
clear_and_set_cell(cell, ["목표 1", "목표 2"], charPr=53, paraPr=3)

# 본문 문단 삽입 (표 안의 동명 텍스트는 자동 무시)
content = [make_para_standalone(31, 2, "본문 내용...")]
insert_paras_after_marker(root, "창업 계기", content)

save_section(tree, "unpacked/Contents/section0.xml")
```

구조 덤프 CLI도 내장:

```bash
python3 scripts/fill_template.py unpacked/Contents/section0.xml
python3 scripts/fill_template.py unpacked/Contents/section0.xml --table-marker "법인명"
```

## 디렉토리 구조

```
hwpxskill/
├── SKILL.md                      # 스킬 정의 + 전체 워크플로우 문서
├── scripts/
│   ├── build_hwpx.py             # 템플릿 + XML → .hwpx 조립
│   ├── analyze_template.py       # HWPX 심층 분석 (스타일 ID / 표 구조)
│   ├── fill_template.py          # 기입식 템플릿 헬퍼 라이브러리 + CLI
│   ├── validate.py               # HWPX 구조 검증
│   ├── text_extract.py           # HWPX 텍스트 추출
│   └── office/{unpack,pack}.py   # HWPX ↔ 디렉토리
├── templates/
│   ├── base/                     # 기본 베이스
│   ├── gonmun/ report/ minutes/ proposal/   # 용도별 오버레이
└── references/
    └── hwpx-format.md            # OWPML XML 레퍼런스
```

## 라이선스

MIT
