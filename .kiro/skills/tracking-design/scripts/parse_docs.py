import re
import sys
from pathlib import Path

from docx import Document
from openpyxl import load_workbook

QUOTE_CHARS = '"\u201c\u201d\u2018\u2019\'"'


def normalize_quotes(s):
    return re.sub(f"[{re.escape(QUOTE_CHARS)}]", '"', s)


def resolve_path(raw):
    p = Path(raw)
    if p.exists():
        return p
    parts = Path(normalize_quotes(raw)).parts
    base = Path(parts[0]) if parts else Path(".")
    for part in parts[1:]:
        candidates = list(base.iterdir()) if base.is_dir() else []
        matched = [c for c in candidates if normalize_quotes(c.name) == part]
        if matched:
            base = matched[0]
        else:
            raise FileNotFoundError(f"找不到文件: {raw}")
    return base


# --------------- PDF ---------------

def parse_pdf(path):
    import pdfplumber
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            tables = page.extract_tables()
            table_text = ""
            for tbl in tables:
                rows = []
                for row in tbl:
                    cells = [str(c).strip() if c else "" for c in row]
                    rows.append("\t".join(cells))
                table_text += "\n" + "\n".join(rows)
            combined = text
            if table_text.strip():
                combined += "\n[表格内容]" + table_text
            pages.append(combined)
    return "\n".join(pages)


def parse_pdf_page_index(path):
    import pdfplumber
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            words = set(w.lower() for w in re.findall(r'[\u4e00-\u9fff]{2,8}|[a-zA-Z_]{3,}', text))
            pages.append((i, text, words))
    return pages


def parse_pdf_bytes(path):
    return Path(path).read_bytes()


# --------------- DOCX ---------------

def parse_docx(path):
    doc = Document(path)
    parts = []
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text)
    for table in doc.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append("\t".join(cells))
        if rows:
            parts.append("[表格内容]")
            parts.extend(rows)
    return "\n".join(parts)


# --------------- XLSX ---------------

def parse_xlsx(path, search=None):
    wb = load_workbook(path, data_only=True)
    lines = []
    keywords = None
    if search:
        keywords = [kw.strip().lower() for kw in search.split(",") if kw.strip()]

    for sheet in wb.sheetnames:
        ws = wb[sheet]
        merge_map = {}
        for mg in ws.merged_cells.ranges:
            val = ws.cell(mg.min_row, mg.min_col).value
            for row in range(mg.min_row, mg.max_row + 1):
                for col in range(mg.min_col, mg.max_col + 1):
                    if row != mg.min_row or col != mg.min_col:
                        merge_map[(row, col)] = val

        all_rows = []
        header = None
        for r_idx, row in enumerate(ws.iter_rows(min_row=1), start=1):
            cells = []
            for c in row:
                v = merge_map.get((r_idx, c.column), c.value)
                cells.append(str(v) if v is not None else "")
            row_text = "\t".join(cells)
            if r_idx == 1:
                header = row_text
            all_rows.append(row_text)

        if keywords:
            matched = []
            for row_text in all_rows:
                row_lower = row_text.lower()
                if any(kw in row_lower for kw in keywords):
                    matched.append(row_text)
            if matched:
                lines.append(f"=== Sheet: {sheet} (匹配 {len(matched)} 行) ===")
                if header:
                    lines.append(header)
                lines.extend(matched)
        else:
            # 无搜索词时只输出概览：行数、列名、前 5 行样例
            lines.append(f"=== Sheet: {sheet} (rows={ws.max_row}, cols={ws.max_column}) ===")
            if header:
                lines.append(f"列名: {header}")
            for sample_row in all_rows[1:6]:
                lines.append(sample_row)
            if len(all_rows) > 6:
                lines.append(f"... 省略 {len(all_rows) - 6} 行，使用 --search 关键词 过滤查看")

    return "\n".join(lines)


# --------------- 统一入口 ---------------

PARSERS = {".pdf": parse_pdf, ".docx": parse_docx, ".xlsx": parse_xlsx}


def parse_file(path, search=None):
    p = resolve_path(path)
    ext = p.suffix.lower()
    if ext == ".xlsx":
        return parse_xlsx(p, search=search)
    parser = PARSERS.get(ext)
    if not parser:
        raise ValueError(f"不支持的文件格式: {p.suffix}")
    return parser(p)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python parse_docs.py <文件路径> [--search kw1,kw2] [--max-chars N]")
        sys.exit(1)

    file_path = sys.argv[1]
    search = None
    max_chars = None

    if "--search" in sys.argv:
        idx = sys.argv.index("--search")
        if idx + 1 < len(sys.argv):
            search = sys.argv[idx + 1]

    if "--max-chars" in sys.argv:
        idx = sys.argv.index("--max-chars")
        if idx + 1 < len(sys.argv):
            max_chars = int(sys.argv[idx + 1])

    result = parse_file(file_path, search=search)

    if max_chars and len(result) > max_chars:
        result = result[:max_chars] + f"\n\n... [已截断，共 {len(result)} 字符，显示前 {max_chars} 字符。使用 --search 关键词 精确查找]"

    print(result)
