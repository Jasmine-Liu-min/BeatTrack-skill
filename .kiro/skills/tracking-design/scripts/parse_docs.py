import re
import sys
from pathlib import Path

from docx import Document
from openpyxl import load_workbook

QUOTE_CHARS = '"\u201c\u201d\u2018\u2019\'"'


def normalize_quotes(s):
    """将所有引号字符统一替换为 ASCII 双引号"""
    return re.sub(f"[{re.escape(QUOTE_CHARS)}]", '"', s)


def resolve_path(raw):
    """尝试直接匹配路径，失败则用引号归一化后在父目录中模糊查找"""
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


# --------------- PDF（pdfplumber，含表格提取） ---------------

def parse_pdf(path):
    import pdfplumber
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            # 提取表格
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
    """返回 [(page_num, text, word_set), ...] 用于 Review HTML 页码定位"""
    import pdfplumber
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            words = set(w.lower() for w in re.findall(r'[\u4e00-\u9fff]{2,8}|[a-zA-Z_]{3,}', text))
            pages.append((i, text, words))
    return pages


def parse_pdf_bytes(path):
    """返回 PDF 原始字节，用于 Review HTML 内嵌"""
    return Path(path).read_bytes()


# --------------- DOCX（含表格提取） ---------------

def parse_docx(path):
    doc = Document(path)
    parts = []
    # 段落
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text)
    # 表格
    for table in doc.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append("\t".join(cells))
        if rows:
            parts.append("[表格内容]")
            parts.extend(rows)
    return "\n".join(parts)


# --------------- XLSX（含合并单元格处理 + 按关键词过滤） ---------------

def parse_xlsx(path, search=None):
    """解析 XLSX。如果 search 不为空，只返回包含任一关键词的行（及表头）。"""
    wb = load_workbook(path, data_only=True)
    lines = []
    keywords = None
    if search:
        keywords = [kw.strip().lower() for kw in search.split(",") if kw.strip()]

    for sheet in wb.sheetnames:
        ws = wb[sheet]
        # 构建合并单元格值映射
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
            # 过滤：只保留包含关键词的行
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
            lines.append(f"=== Sheet: {sheet} (rows={ws.max_row}, cols={ws.max_column}) ===")
            lines.extend(all_rows)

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
        print("用法: python parse_docs.py <文件路径> [--search 关键词1,关键词2]")
        sys.exit(1)

    file_path = sys.argv[1]
    search = None
    if "--search" in sys.argv:
        idx = sys.argv.index("--search")
        if idx + 1 < len(sys.argv):
            search = sys.argv[idx + 1]

    print(parse_file(file_path, search=search))
