"""
生成自包含的双栏 Review HTML：左栏 PDF.js 渲染内嵌 PDF，右栏埋点方案，点击跳页。
PDF.js 内嵌（离线可用），页码定位使用 TF-IDF 加权匹配。
用法: python generate_review_html.py <prd.pdf> <tracking_result.json> [输出html路径]
"""
import base64
import html
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from string import Template

_SCRIPT_DIR = Path(__file__).parent

_STOP = {'上报', '对应', '如果', '通过', '进行', '需要', '已有', '验证', '即可',
         '是否', '正确', '包含', '支持', '展示', '配置', '类型', '名称',
         '数据', '功能', '设计', '方案', '事件', '说明', '情况',
         'value', 'name', 'type', 'the', 'and'}


def _words(text):
    return set(w for w in re.findall(r'[\u4e00-\u9fff]{2,8}|[a-zA-Z_]{3,}', text)
               if w.lower() not in _STOP)


def build_page_index(pdf_path):
    from parse_docs import parse_pdf_page_index
    return parse_pdf_page_index(pdf_path)


def _build_idf(pages):
    """计算每个词的 IDF 值：log(总页数 / 包含该词的页数)"""
    n = len(pages)
    doc_freq = {}
    for _, _, pwords in pages:
        for w in pwords:
            doc_freq[w] = doc_freq.get(w, 0) + 1
    return {w: math.log(n / df) for w, df in doc_freq.items()}


def find_pages(keywords, pages, idf, min_hits=2):
    scores = []
    for pnum, text, pwords in pages:
        hit_score = 0
        hit_count = 0
        for kw in keywords:
            if kw.lower() in pwords:
                hit_count += 1
                hit_score += idf.get(kw.lower(), 1.0)
        if hit_count >= min_hits:
            scores.append((pnum, hit_count, hit_score))
    scores.sort(key=lambda x: -x[2])
    return [(s[0], s[1]) for s in scores[:3]]


def build_all_mappings(data, pages):
    idf = _build_idf(pages)
    mapping = {}

    def _map(key, text, min_h=2):
        kws = _words(text)
        hits = find_pages(kws, pages, idf, min_h)
        if hits:
            mapping[key] = {"page": hits[0][0]}

    _map("objective", data.get("objective", ""), 1)
    _map("background", data.get("background", ""), 1)
    for i, f in enumerate(data.get("features", [])):
        _map(f"feature_{i}", f"{f.get('name', '')} {f.get('description', '')}")
    for i, m in enumerate(data.get("metrics", [])):
        _map(f"metric_{i}", f"{m.get('name', '')} {m.get('formula', '')}")
    for item in data.get("tracking_items", []):
        attrs = " ".join(a.get("value", "") for a in item.get("attributes", []))
        _map(f"track_{item['id']}", f"{item.get('scene', '')} {item.get('note', '')} {attrs}")
    for i, t in enumerate(data.get("tags", [])):
        _map(f"tag_{i}", f"{t.get('name', '')} {t.get('description', '')} {t.get('consumption_scene', '')}")
    for i, exp in enumerate(data.get("ab_experiments", [])):
        _map(f"ab_{i}", exp.get("original_text", exp.get("name", "")))
    for i, dr in enumerate(data.get("data_requirements", [])):
        _map(f"datareq_{i}", f"{dr.get('name', '')} {dr.get('description', '')} {dr.get('source', '')}")
    return mapping


def render_right(data):
    h = html.escape
    P = []
    P.append(f'<div class="section clickable" data-ref="objective"><div class="sec-title">需求目标</div><p>{h(data.get("objective", ""))}</p></div>')
    P.append(f'<div class="section clickable" data-ref="background"><div class="sec-title">需求背景</div><p>{h(data.get("background", ""))}</p></div>')
    for i, f in enumerate(data.get("features", [])):
        P.append(f'<div class="section clickable" data-ref="feature_{i}"><div class="sec-title">{h(f.get("name", ""))}</div><p>{h(f.get("description", ""))}</p></div>')
    metrics = data.get("metrics", [])
    if metrics:
        P.append('<div class="sec-title" style="margin-top:20px">关注指标</div>')
        P.append('<table class="tbl"><tr><th>指标</th><th>公式</th><th>重要性</th></tr>')
        for i, m in enumerate(metrics):
            P.append(f'<tr class="clickable" data-ref="metric_{i}"><td>{h(m.get("name", ""))}</td><td>{h(m.get("formula", ""))}</td><td>{h(m.get("importance", ""))}</td></tr>')
        P.append('</table>')
    P.append('<div class="sec-title" style="margin-top:20px">埋点设计</div>')
    for item in data.get("tracking_items", []):
        iid = item["id"]
        new_tag = '<span class="tag-new">新增</span>' if item.get("is_new") else ""
        attrs_html = "".join(f'<div>-{h(a["name"])}={h(a.get("value", ""))}</div>' for a in item.get("attributes", []))
        note = item.get("note", "")
        note_html = f'<div class="note">{h(note)}</div>' if note else ""
        P.append(f'<div class="section track clickable" data-ref="track_{iid}"><div class="track-head">{iid}. {h(item.get("scene", ""))}</div><div class="track-event">事件名：{h(item.get("event_name", ""))}{new_tag}</div>{note_html}<div class="attrs">{attrs_html}</div></div>')
    tags = data.get("tags", [])
    if tags:
        P.append('<div class="sec-title" style="margin-top:20px">标签需求</div>')
        for i, t in enumerate(tags):
            P.append(f'<div class="section clickable" data-ref="tag_{i}"><b>{h(t.get("name", ""))}</b> ({h(t.get("type", ""))}) — {h(t.get("description", ""))}<br><span class="note">优先级：{h(t.get("priority", ""))}</span></div>')
    ab = data.get("ab_experiments", [])
    if ab:
        P.append('<div class="sec-title" style="margin-top:20px">AB 实验审查</div>')
        for i, exp in enumerate(ab):
            review = exp.get("review", {})
            issues = "".join(f'<div class="issue">⚠ {h(s)}</div>' for s in review.get("issues", []))
            sugs = "".join(f'<div class="sug">💡 {h(s)}</div>' for s in review.get("suggestions", []))
            P.append(f'<div class="section clickable" data-ref="ab_{i}"><b>{h(exp.get("name", ""))}</b>{issues}{sugs}</div>')
    drs = data.get("data_requirements", [])
    if drs:
        P.append('<div class="sec-title" style="margin-top:20px">大数据加工需求</div>')
        for i, dr in enumerate(drs):
            P.append(f'<div class="section clickable" data-ref="datareq_{i}"><b>{h(dr.get("name", ""))}</b> — {h(dr.get("description", ""))}<br><span class="note">粒度：{h(dr.get("granularity", ""))} | 更新：{h(dr.get("update_frequency", ""))}</span></div>')
    return "\n".join(P)


HTML_TPL = Template("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>${title} - Review</title>
<script>${pdfjs_code}</script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,"Microsoft YaHei",sans-serif;height:100vh;display:flex;flex-direction:column;background:#f0f0f0}
.header{background:#1a1a2e;color:#fff;padding:10px 24px;display:flex;align-items:center;gap:16px;flex-shrink:0}
.header h1{font-size:17px;font-weight:600}
.header .hint{font-size:12px;color:#8888aa}
.main{display:flex;flex:1;overflow:hidden}
.left{flex:1;background:#525659;overflow-y:auto;display:flex;flex-direction:column;align-items:center;padding:10px 0}
.left canvas{display:block;margin:6px auto;box-shadow:0 2px 8px rgba(0,0,0,.3)}
.page-num{color:#aaa;font-size:11px;margin:2px 0 8px}
.right{width:480px;min-width:380px;overflow-y:auto;padding:16px 20px;background:#fafbfc;border-left:1px solid #ddd}
.sec-title{font-size:15px;font-weight:700;color:#1a1a2e;margin:14px 0 6px;padding-top:8px;border-top:1px solid #eee}
.sec-title:first-child{border-top:none;margin-top:0}
.section{padding:10px 14px;margin-bottom:8px;border-radius:8px;border:1px solid #e8e8e8;background:#fff;font-size:13px;line-height:1.7;cursor:pointer;transition:all .15s}
.section:hover{border-color:#4a90d9;box-shadow:0 1px 6px rgba(74,144,217,.12)}
.section.active{border-color:#4a90d9;background:#eef4fc}
.section p{margin:4px 0 0}
tr.clickable{cursor:pointer}
tr.clickable:hover td{background:#eef4fc}
tr.clickable.active td{background:#ddeaf8}
.track{border-left:3px solid #4a90d9}
.track-head{font-weight:600;font-size:14px;color:#1a1a2e}
.track-event{font-size:12px;color:#4a90d9;margin-top:3px}
.note{font-size:12px;color:#888;margin-top:3px}
.attrs{font-size:12px;color:#555;margin-top:4px;padding-left:10px}
.attrs div{margin-bottom:1px}
.tag-new{background:#e74c3c;color:#fff;font-size:10px;padding:1px 5px;border-radius:3px;margin-left:4px}
.tbl{width:100%;border-collapse:collapse;font-size:12px;margin:6px 0 12px}
.tbl th{background:#f0f0f0;padding:6px 8px;text-align:left;font-weight:600}
.tbl td{padding:6px 8px;border-bottom:1px solid #eee;vertical-align:top}
.issue{font-size:12px;color:#c0392b;margin:3px 0}
.sug{font-size:12px;color:#27ae60;margin:3px 0}
.page-badge{display:inline-block;background:#4a90d9;color:#fff;font-size:10px;padding:1px 6px;border-radius:3px;margin-right:6px;vertical-align:middle}
</style>
</head>
<body>
<div class="header">
  <h1>📋 ${title}</h1>
  <span class="hint">点击右侧任意板块 → 左侧 PDF 跳转到对应页</span>
</div>
<div class="main">
  <div class="left" id="pdfContainer"></div>
  <div class="right">${right_html}</div>
</div>
<script>
const WORKER_CODE=atob('${worker_b64}');
const workerBlob=new Blob([WORKER_CODE],{type:'application/javascript'});
pdfjsLib.GlobalWorkerOptions.workerSrc=URL.createObjectURL(workerBlob);

const PDF_DATA=atob('${pdf_b64}');
const M=${mapping_json};

const container=document.getElementById('pdfContainer');
const pageElements={};

(async()=>{
  const data=new Uint8Array(PDF_DATA.length);
  for(let i=0;i<PDF_DATA.length;i++) data[i]=PDF_DATA.charCodeAt(i);
  const pdf=await pdfjsLib.getDocument({data}).promise;
  for(let i=1;i<=pdf.numPages;i++){
    const page=await pdf.getPage(i);
    const scale=1.5;
    const vp=page.getViewport({scale});
    const canvas=document.createElement('canvas');
    canvas.width=vp.width;
    canvas.height=vp.height;
    canvas.id='page-'+i;
    canvas.style.width=Math.min(vp.width, container.clientWidth-20)+'px';
    canvas.style.height='auto';
    container.appendChild(canvas);
    const label=document.createElement('div');
    label.className='page-num';
    label.textContent='— '+i+' / '+pdf.numPages+' —';
    container.appendChild(label);
    pageElements[i]=canvas;
    await page.render({canvasContext:canvas.getContext('2d'),viewport:vp}).promise;
  }
})();

let active=null;
document.querySelectorAll('.clickable').forEach(el=>{
  const ref=el.dataset.ref;
  const info=M[ref];
  if(info){
    const badge=document.createElement('span');
    badge.className='page-badge';
    badge.textContent='P'+info.page;
    const target=el.querySelector('.track-head')||el.querySelector('.sec-title')||el.querySelector('b')||el.querySelector('td');
    if(target) target.prepend(badge); else el.prepend(badge);
  }
  el.addEventListener('click',()=>{
    if(active) active.classList.remove('active');
    el.classList.add('active');
    active=el;
    if(!info) return;
    const canvas=pageElements[info.page];
    if(canvas) canvas.scrollIntoView({behavior:'smooth',block:'start'});
  });
});
</script>
</body>
</html>""")


def main():
    if len(sys.argv) < 3:
        print("用法: python generate_review_html.py <prd.pdf> <tracking_result.json> [输出路径]")
        sys.exit(1)
    pdf_path, json_path = sys.argv[1], sys.argv[2]
    out_path = sys.argv[3] if len(sys.argv) > 3 else None

    # 添加 scripts 目录到 path 以便导入 parse_docs
    sys.path.insert(0, str(_SCRIPT_DIR))
    pages = build_page_index(pdf_path)
    pdf_b64 = base64.b64encode(Path(pdf_path).read_bytes()).decode()

    # 内嵌 PDF.js
    pdfjs_path = _SCRIPT_DIR / "pdfjs.min.js"
    worker_path = _SCRIPT_DIR / "pdfjs.worker.min.js"
    pdfjs_code = pdfjs_path.read_text(encoding="utf-8")
    worker_b64 = base64.b64encode(worker_path.read_bytes()).decode()

    with open(json_path, "r", encoding="utf-8") as f:
        text = f.read().replace("\u201c", '"').replace("\u201d", '"')
    data = json.loads(text)
    mapping = build_all_mappings(data, pages)

    title = data.get("title", "埋点方案")
    if not out_path:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = f"output/{title}-Review_{ts}.html"

    result = HTML_TPL.safe_substitute(
        title=html.escape(title),
        pdf_b64=pdf_b64,
        pdfjs_code=pdfjs_code,
        worker_b64=worker_b64,
        right_html=render_right(data),
        mapping_json=json.dumps(mapping, ensure_ascii=False),
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(result)
    print(f"已生成: {out_path}")


if __name__ == "__main__":
    main()
