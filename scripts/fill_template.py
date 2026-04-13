#!/usr/bin/env python3
"""
fill_template.py — HWPX 기입식 템플릿 채우기 헬퍼 라이브러리.

기존 HWPX 문서(신청서·사업계획서 등)의 구조·스타일을 보존한 채로:
  1) 특정 표 셀의 내용을 교체
  2) 특정 가이드 문단 뒤에 본문 문단을 삽입
하는 워크플로우를 지원한다.

핵심 설계 원칙:
- 표 내부 텍스트는 "같은 본문 텍스트처럼 보여도" 구분해서 매칭한다.
  (목차 표에 "◦ 업무 파트너…" 같은 안내문이 있어도 본문 문단이 아닌 것으로 취급)
- charPrIDRef / paraPrIDRef는 사용자가 명시적으로 지정한 값만 사용한다.
  (자동 추론하지 않음 — 템플릿마다 스타일 ID가 다르므로)

사용 패턴:
    from fill_template import (
        parse_section, save_section,
        find_table_by_marker, get_table_cell, clear_and_set_cell,
        make_para, make_multirun_para,
        insert_paras_after_marker,
    )

    tree, root = parse_section("unpacked/Contents/section0.xml")

    # (1) 표 셀 교체
    tbl = find_table_by_marker(root, "법인명")
    cell = get_table_cell(tbl, row=12, col=1)
    clear_and_set_cell(cell, ["새 내용 1", "새 내용 2"], charPr=53, paraPr=3)

    # (2) 본문 문단 삽입 (표 안의 동명 텍스트는 무시)
    paragraphs = [
        make_multirun_para(31, [(49, "▶ 창업 계기")]),
        make_para_standalone(31, 2, "본문 내용..."),
    ]
    insert_paras_after_marker(root, "창업 계기 및 서비스", paragraphs)

    save_section(tree, "unpacked/Contents/section0.xml")
"""

from lxml import etree

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HS = "{http://www.hancom.co.kr/hwpml/2011/section}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"


# =========================================================================
# I/O
# =========================================================================

def parse_section(path):
    """section0.xml을 파싱해서 (tree, root) 튜플을 반환."""
    parser = etree.XMLParser(remove_blank_text=False)
    tree = etree.parse(path, parser)
    return tree, tree.getroot()


def save_section(tree, path):
    """수정된 tree를 section0.xml로 저장."""
    tree.write(path, xml_declaration=True, encoding="UTF-8", pretty_print=True)


# =========================================================================
# Paragraph builders
# =========================================================================

def make_para_standalone(paraPr, charPr, text, pid="0"):
    """독립 문단 엘리먼트 생성 (parent에 attach하지 않음)."""
    p = etree.Element(f"{HP}p")
    p.set("id", pid)
    p.set("paraPrIDRef", str(paraPr))
    p.set("styleIDRef", "0")
    p.set("pageBreak", "0")
    p.set("columnBreak", "0")
    p.set("merged", "0")
    run = etree.SubElement(p, f"{HP}run")
    run.set("charPrIDRef", str(charPr))
    t = etree.SubElement(run, f"{HP}t")
    t.text = text
    return p


def make_multirun_para(paraPr, runs, pid="0"):
    """여러 run을 가진 문단 생성. runs = [(charPr, text), ...]"""
    p = etree.Element(f"{HP}p")
    p.set("id", pid)
    p.set("paraPrIDRef", str(paraPr))
    p.set("styleIDRef", "0")
    p.set("pageBreak", "0")
    p.set("columnBreak", "0")
    p.set("merged", "0")
    for charPr, text in runs:
        run = etree.SubElement(p, f"{HP}run")
        run.set("charPrIDRef", str(charPr))
        t = etree.SubElement(run, f"{HP}t")
        t.text = text
    return p


def make_para_in_parent(parent, paraPr, charPr, text, pid="0"):
    """부모 엘리먼트(subList 등) 아래에 문단을 추가."""
    p = etree.SubElement(parent, f"{HP}p")
    p.set("id", pid)
    p.set("paraPrIDRef", str(paraPr))
    p.set("styleIDRef", "0")
    p.set("pageBreak", "0")
    p.set("columnBreak", "0")
    p.set("merged", "0")
    run = etree.SubElement(p, f"{HP}run")
    run.set("charPrIDRef", str(charPr))
    t = etree.SubElement(run, f"{HP}t")
    t.text = text
    return p


# =========================================================================
# Table navigation
# =========================================================================

def find_table_by_marker(root, marker_text):
    """marker_text를 포함하는 첫 번째 표 엘리먼트를 반환."""
    for tbl in root.iter(f"{HP}tbl"):
        for t in tbl.iter(f"{HP}t"):
            if t.text and marker_text in t.text:
                return tbl
    return None


def find_tables_by_marker(root, marker_text):
    """marker_text를 포함하는 모든 표 엘리먼트 리스트."""
    result = []
    for tbl in root.iter(f"{HP}tbl"):
        for t in tbl.iter(f"{HP}t"):
            if t.text and marker_text in t.text:
                result.append(tbl)
                break
    return result


def get_table_cell(tbl, row, col):
    """표의 (row, col) 위치 셀을 반환. colSpan 때문에 물리적 셀 인덱스 사용."""
    rows = tbl.findall(f"{HP}tr")
    if row >= len(rows):
        return None
    cells = rows[row].findall(f"{HP}tc")
    if col >= len(cells):
        return None
    return cells[col]


def clear_and_set_cell(tc, texts, charPr, paraPr):
    """셀의 기존 문단을 모두 제거하고 새 문단들을 추가한다.

    texts: 문단별 텍스트 리스트. 각 항목이 하나의 <hp:p>가 됨.
    charPr / paraPr: 새 문단에 적용할 스타일 ID (템플릿 분석 결과에서 가져올 것).
    """
    sublist = tc.find(f"{HP}subList")
    if sublist is None:
        return
    for p in sublist.findall(f"{HP}p"):
        sublist.remove(p)
    for txt in texts:
        make_para_in_parent(sublist, paraPr, charPr, txt)


def set_cell_text_preserve(tc, text, charPr=None):
    """셀의 첫 문단 텍스트만 교체하고 구조는 유지. charPr 지정 시 함께 변경."""
    sublist = tc.find(f"{HP}subList")
    if sublist is None:
        return
    for p in sublist.findall(f"{HP}p"):
        for run in p.findall(f"{HP}run"):
            t = run.find(f"{HP}t")
            if t is not None:
                t.text = text
                if charPr is not None:
                    run.set("charPrIDRef", str(charPr))
                return


# =========================================================================
# Section-level paragraph insertion
# =========================================================================

def insert_paras_after_marker(root, marker_text, paragraphs, occurrence=1):
    """섹션 직계 자식인 <hp:p> 중에서 marker_text를 포함하는 것을 찾아
    그 뒤에 paragraphs를 삽입한다.

    **중요**: 표 내부 텍스트는 매칭하지 않는다.
    목차·안내 표에 같은 텍스트가 있어도 본문 문단만 정확히 찾는다.

    occurrence: 몇 번째 매치를 쓸지 (1-based).
    """
    sec = root
    children = list(sec)
    count = 0

    for i, child in enumerate(children):
        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag != "p":
            continue

        # paragraph의 직계 run 중 table이 아닌 것만 검사
        found = False
        for run in child.findall(f"{HP}run"):
            if run.find(f"{HP}tbl") is not None:
                continue
            for t in run.findall(f"{HP}t"):
                if t.text and marker_text in t.text:
                    found = True
                    break
            if found:
                break

        if found:
            count += 1
            if count == occurrence:
                for j, para in enumerate(paragraphs):
                    sec.insert(i + 1 + j, para)
                return True
    return False


def replace_para_text(root, marker_text, new_text, occurrence=1):
    """marker_text를 포함하는 본문 문단(표 제외)의 텍스트를 new_text로 교체."""
    count = 0
    for child in root:
        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag != "p":
            continue
        for run in child.findall(f"{HP}run"):
            if run.find(f"{HP}tbl") is not None:
                continue
            for t in run.findall(f"{HP}t"):
                if t.text and marker_text in t.text:
                    count += 1
                    if count == occurrence:
                        t.text = new_text
                        return True
    return False


# =========================================================================
# Diagnostic helpers
# =========================================================================

def dump_section_structure(root, max_text_len=60):
    """섹션 구조를 한 줄씩 출력 (디버깅용).
    각 직계 자식 <hp:p>가 표를 포함하는지, 어떤 텍스트를 가지는지 보여준다.
    """
    lines = []
    for i, child in enumerate(root):
        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag != "p":
            lines.append(f"{i:3d} {tag}")
            continue

        has_tbl = child.find(f".//{HP}tbl") is not None
        texts = []
        for run in child.findall(f"{HP}run"):
            if run.find(f"{HP}tbl") is not None:
                for t in run.iter(f"{HP}t"):
                    if t.text and t.text.strip():
                        texts.append(f"[TBL:{t.text.strip()[:40]}]")
                        break
            else:
                for t in run.findall(f"{HP}t"):
                    if t.text and t.text.strip():
                        texts.append(t.text.strip()[:max_text_len])
        text = " | ".join(texts) if texts else "(empty)"
        prefix = "P+TBL" if has_tbl else "P"
        lines.append(f"{i:3d} {prefix:6s} {text}")
    return "\n".join(lines)


def dump_table_cells(tbl, max_text_len=50):
    """특정 표의 셀 구조를 출력 (row, col, colSpan, rowSpan, text)."""
    lines = []
    rows = tbl.findall(f"{HP}tr")
    lines.append(f"Total rows: {len(rows)}")
    for ri, tr in enumerate(rows):
        cells = tr.findall(f"{HP}tc")
        lines.append(f"\nRow {ri}: {len(cells)} cells")
        for ci, tc in enumerate(cells):
            addr = tc.find(f"{HP}cellAddr")
            span = tc.find(f"{HP}cellSpan")
            addr_str = ""
            if addr is not None:
                addr_str = f"col={addr.get('colAddr')} row={addr.get('rowAddr')}"
            span_str = ""
            if span is not None:
                span_str = f"colSpan={span.get('colSpan')} rowSpan={span.get('rowSpan')}"

            texts = []
            for t in tc.iter(f"{HP}t"):
                if t.text:
                    texts.append(t.text)
            text = " | ".join(texts)[:max_text_len]
            lines.append(f"  Cell[{ci}] {addr_str} {span_str}: \"{text}\"")
    return "\n".join(lines)


# =========================================================================
# CLI entry point: dump structure for inspection
# =========================================================================

if __name__ == "__main__":
    import argparse
    import sys

    # Windows 콘솔 UTF-8 강제 (◦, ▶ 등 유니코드 문자 출력용)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="HWPX section0.xml 구조 덤프")
    ap.add_argument("section_xml", help="path to unpacked section0.xml")
    ap.add_argument("--table-marker", help="특정 표만 덤프 (marker text)")
    args = ap.parse_args()

    tree, root = parse_section(args.section_xml)

    if args.table_marker:
        tbl = find_table_by_marker(root, args.table_marker)
        if tbl is None:
            print(f"Table with marker '{args.table_marker}' not found", file=sys.stderr)
            sys.exit(1)
        print(dump_table_cells(tbl))
    else:
        print(dump_section_structure(root))
