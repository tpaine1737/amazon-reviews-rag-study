"""Generate the blind second-pass review page (evaluation/review/blind_review.html, git-ignored).

For every drafted question the page shows the question and every canonical source of the product.
The reviewer records an independent answerability judgement and short answer first; only then can
the draft gold be revealed, after which the first-pass inputs are locked. The reviewer then accepts,
revises or rejects. State is kept in the browser's localStorage and exported as JSON.

Run: uv run python scripts/make_blind_review.py   then open the file in a browser.
"""

import hashlib
import json

from rag_assessment.config import ROOT
from rag_assessment.evalset import load_corpus, meta_texts

OUT = ROOT / "evaluation/review/blind_review.html"


def sources_for(parent: str, reviews: dict, metas: dict) -> list[dict]:
    m = metas[parent]
    t = m["typed"]
    fields = [{"path": p, "text": x} for p, x in meta_texts(m)]
    fields += [{"path": f"typed.{k}", "text": str(t[k])} for k in ("price_usd_at_crawl", "average_rating", "rating_number") if t[k] is not None]
    out = [{"source_id": m["source_id"], "type": "metadata", "header": "Product listing (metadata)", "fields": fields}]
    for r in sorted(reviews[parent], key=lambda r: r["source_id"]):
        ty = r["typed"]
        out.append({"source_id": r["source_id"], "type": "review",
                    "header": f"Review · rating {ty['rating']:.0f}/5 · {ty['review_date_utc']} · variant {r['raw']['asin']}",
                    "fields": [{"path": "title", "text": r["normalized"]["title"]}, {"path": "text", "text": r["normalized"]["text"]}]})
    return out


def main() -> None:
    reviews, metas = load_corpus()
    qs = [json.loads(line) for line in (ROOT / "evaluation/questions.jsonl").open(encoding="utf-8")]
    data = []
    for q in sorted(qs, key=lambda q: q["question_id"]):
        parent = q["scope"]["group_id"]
        data.append({
            "qid": q["question_id"], "question": q["question"], "sources": sources_for(parent, reviews, metas),
            "gold": {k: q[k] for k in ("split", "category", "tags", "answerability", "expected_answer", "expected_behavior",
                                        "required_facts", "unresolved_requests", "required_evidence_sets", "evidence_spans",
                                        "checks", "forbidden_inferences")},
        })
    version = hashlib.sha256((ROOT / "evaluation/questions.jsonl").read_bytes()).hexdigest()[:12]
    html = TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__VERSION__", version)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(data)} questions, questions.jsonl {version})")


TEMPLATE = r"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kör Kontrol</title>
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1c1c1a;--muted:#6b6b66;--line:#e2e1dc;--accent:#2f5d8a;--ok:#2e7d4f;--warn:#a86b00;--bad:#b3261e;--mark:#fff1a8}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--card:#1f1f1d;--ink:#ecebe6;--muted:#a3a29b;--line:#34332f;--accent:#8ab4e0;--ok:#6cc08b;--warn:#e0b05a;--bad:#f08a80;--mark:#5a4d10}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:2}
header h1{font-size:16px;margin:0}main{max-width:980px;margin:0 auto;padding:16px}
.bar{flex:1;min-width:120px;height:8px;background:var(--line);border-radius:4px;overflow:hidden}.bar i{display:block;height:100%;background:var(--ok)}
button{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff}button:disabled{opacity:.45;cursor:not-allowed}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
.q{font-size:17px;font-weight:600;margin:4px 0 12px}.meta{color:var(--muted);font-size:13px}
.src{border:1px solid var(--line);border-radius:8px;padding:10px;margin:8px 0}.src h4{margin:0 0 6px;font-size:13px;color:var(--muted)}
.f{margin:2px 0;font-size:14px}.f b{color:var(--muted);font-weight:500}mark{background:var(--mark);color:inherit}
label{display:block;margin:6px 0}textarea,input[type=text]{width:100%;font:inherit;padding:6px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}
.row{display:flex;gap:16px;flex-wrap:wrap}.gold{border-left:4px solid var(--accent);padding-left:12px;margin-top:12px}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;border:1px solid var(--line);font-size:12px;margin-right:4px}
.decision label{display:inline-block;margin-right:14px}.done{color:var(--ok)}.nav{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.nav button.cur{outline:2px solid var(--accent)}.nav button.ok{border-color:var(--ok)}.nav button.rev{border-color:var(--warn)}.nav button.rej{border-color:var(--bad)}
pre{white-space:pre-wrap;font-size:12px;background:var(--bg);padding:8px;border-radius:6px}
</style></head><body>
<header><h1>Kör kontrol · değerlendirme seti</h1><span class="meta">sürüm __VERSION__</span>
<div class="bar"><i id="prog"></i></div><span id="count" class="meta"></span>
<input id="reviewer" type="text" placeholder="Kontrol eden" style="width:160px">
<button onclick="exportJSON()" class="primary">Sonuçları indir (JSON)</button><button onclick="showJSON()">İndirme olmazsa: kopyala / göster</button></header>
<main><div id="jsonbox" class="card" style="display:none"><b>Sonuç JSON</b> <span id="copystate" class="meta"></span><p class="meta">Panoya kopyalandıysa bir metin dosyasına yapıştırıp <code>~/Downloads/blind_review_results.json</code> olarak kaydet; kopyalanmadıysa aşağıdaki metnin tamamını seçip kopyala.</p><textarea id="jsontext" rows="8" readonly></textarea></div><div class="nav" id="nav"></div><div id="view"></div>
<p class="meta">Önce kaynakları okuyup kendi kararını ver; gold ancak bundan sonra açılır ve ilk kararın kilitlenir. İlerleme bu tarayıcıda saklanır.</p></main>
<script>
const DATA = __DATA__; const KEY = "blind-review-__VERSION__";
let S = {}; try { S = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { S = {}; }
let cur = 0;
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} render(); };
const st = q => (S[q.qid] ||= {first: {answerability: "", answer: "", sources: []}, revealed: false, decision: "", note: ""});
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function highlight(text, spans) {
  const r = spans.filter(s => s.start !== null).sort((a, b) => a.start - b.start); let out = "", pos = 0;
  for (const s of r) { if (s.start < pos) continue; out += esc(text.slice(pos, s.start)) + "<mark title='" + s.evidence_id + "'>" + esc(text.slice(s.start, s.end)) + "</mark>"; pos = s.end; }
  return out + esc(text.slice(pos));
}
function render() {
  const q = DATA[cur], s = st(q), reviewer = document.getElementById("reviewer");
  if (S._reviewer && !reviewer.value) reviewer.value = S._reviewer;
  const done = DATA.filter(x => S[x.qid] && S[x.qid].decision).length;
  document.getElementById("prog").style.width = (100 * done / DATA.length) + "%";
  document.getElementById("count").textContent = done + " / " + DATA.length + " tamamlandı";
  document.getElementById("nav").innerHTML = DATA.map((x, i) => { const d = (S[x.qid] || {}).decision;
    return `<button class="${i === cur ? "cur" : ""} ${d === "accept" ? "ok" : d === "revise" ? "rev" : d === "reject" ? "rej" : ""}" onclick="cur=${i};render()">${i + 1}</button>`; }).join("");
  const g = q.gold, spansBy = {};
  for (const e of g.evidence_spans) (spansBy[e.source_id + "|" + e.field_path] ||= []).push(e);
  const srcHTML = q.sources.map(src => `<div class="src"><h4>[${src.source_id}] ${esc(src.header)}
      ${s.revealed ? "" : `<label style="display:inline;margin-left:8px"><input type="checkbox" ${s.first.sources.includes(src.source_id) ? "checked" : ""} onchange="toggleSrc('${src.source_id}')"> cevabı destekliyor</label>`}</h4>
      ${src.fields.map(f => `<div class="f"><b>${esc(f.path)}:</b> ${s.revealed ? highlight(f.text, spansBy[src.source_id + "|" + f.path] || []) : esc(f.text)}</div>`).join("")}</div>`).join("");
  const lock = s.revealed ? "disabled" : "";
  const opt = (v, t) => `<label style="display:inline-block;margin-right:14px"><input type="radio" name="ans" value="${v}" ${s.first.answerability === v ? "checked" : ""} ${lock} onchange="setFirst('answerability','${v}')"> ${t}</label>`;
  let gold = "";
  if (s.revealed) {
    const facts = g.required_facts.map(f => `<li><b>${f.fact_id}</b> ${esc(f.text)}${f.acceptable_variants.length ? ` <span class="meta">(kabul: ${esc(f.acceptable_variants.join("; "))})</span>` : ""}</li>`).join("");
    const unres = g.unresolved_requests.map(u => `<li><b>${u.request_id}</b> ${esc(u.text)} — <span class="meta">${esc(u.expected_handling)}</span></li>`).join("");
    const ev = g.evidence_spans.map(e => `<li><b>${e.evidence_id}</b> [${e.source_id} · ${esc(e.field_path)} · ${e.role}] “${esc(e.quote)}” → ${e.supports_fact_ids.join(", ") || "—"}</li>`).join("");
    gold = `<div class="gold"><div><span class="pill">${g.split}</span><span class="pill">${g.category}</span><span class="pill">${g.answerability}</span>${g.tags.map(t => `<span class="pill">${t}</span>`).join("")}</div>
      <p><b>Taslak cevap:</b> ${esc(g.expected_answer)}</p>${facts ? `<p><b>Gerekli fact'ler</b></p><ul>${facts}</ul>` : ""}${unres ? `<p><b>Desteklenmeyen istekler</b></p><ul>${unres}</ul>` : ""}
      <p><b>Kanıtlar</b> (kaynaklarda sarıyla işaretli)</p><ul>${ev}</ul><p class="meta">Yeterli setler (dış liste VEYA, iç liste VE): ${esc(JSON.stringify(g.required_evidence_sets))}</p>
      ${g.forbidden_inferences.length ? `<p class="meta">Yasak çıkarımlar: ${esc(g.forbidden_inferences.join("; "))}</p>` : ""}
      ${Object.keys(g.checks).length ? `<p><b>Kontroller</b></p><pre>${esc(JSON.stringify(g.checks, null, 2))}</pre>` : ""}
      <p class="meta">Senin ilk kararın: <b>${s.first.answerability}</b> — ${esc(s.first.answer)}</p>
      <div class="decision"><b>Karar:</b> ${["accept:Kabul", "revise:Düzelt", "reject:Reddet"].map(x => { const [v, t] = x.split(":");
        return `<label><input type="radio" name="dec" value="${v}" ${s.decision === v ? "checked" : ""} onchange="setDec('${v}')"> ${t}</label>`; }).join("")}</div>
      <label>Not (düzeltme/ret gerekçesi): <textarea rows="2" oninput="setNote(this.value)">${esc(s.note)}</textarea></label></div>`;
  }
  document.getElementById("view").innerHTML = `<div class="card"><div class="meta">Soru ${cur + 1} / ${DATA.length} · ${q.qid}</div><div class="q">${esc(q.question)}</div>
    ${srcHTML}<div class="card" style="margin-top:12px"><b>1. Kendi kararın (gold gizli)</b><div>${opt("answerable", "Cevaplanabilir")}${opt("partial", "Kısmen")}${opt("insufficient", "Kanıt yetersiz")}</div>
    <label>Kısa cevabın: <textarea rows="2" ${lock} oninput="setFirst('answer', this.value)">${esc(s.first.answer)}</textarea></label>
    ${s.revealed ? "<span class='done'>İlk karar kilitlendi.</span>" : `<button class="primary" ${s.first.answerability ? "" : "disabled"} onclick="reveal()">Gold'u göster</button>`}</div>${gold}
    <div class="row" style="margin-top:12px"><button onclick="cur=Math.max(0,cur-1);render()">← Önceki</button><button onclick="cur=Math.min(DATA.length-1,cur+1);render()">Sonraki →</button></div></div>`;
}
function setFirst(k, v) { const s = st(DATA[cur]); if (s.revealed) return; s.first[k] = v; if (k === "answerability") save(); else { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} } }
function toggleSrc(id) { const s = st(DATA[cur]); if (s.revealed) return; const i = s.first.sources.indexOf(id); i < 0 ? s.first.sources.push(id) : s.first.sources.splice(i, 1); save(); }
function reveal() { const s = st(DATA[cur]); if (!s.first.answerability) return; s.revealed = true; s.revealed_at = new Date().toISOString(); save(); }
function setDec(v) { const s = st(DATA[cur]); s.decision = v; s.decided_at = new Date().toISOString(); save(); }
function setNote(v) { st(DATA[cur]).note = v; try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }
document.getElementById("reviewer").addEventListener("input", e => { S._reviewer = e.target.value; try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (err) {} });
function resultsJSON() {
  return JSON.stringify({questions_version: "__VERSION__", reviewer: S._reviewer || "", exported_at: new Date().toISOString(),
    review_mode: "independent_human_blind_review", results: DATA.map(q => ({question_id: q.qid, ...(S[q.qid] || {})}))}, null, 2);
}
async function showJSON() {
  const text = resultsJSON(), box = document.getElementById("jsonbox"), ta = document.getElementById("jsontext");
  box.style.display = "block"; ta.value = text; ta.select();
  let ok = false; try { await navigator.clipboard.writeText(text); ok = true; } catch (e) { try { ok = document.execCommand("copy"); } catch (e2) {} }
  document.getElementById("copystate").textContent = ok ? "panoya kopyalandı" : "otomatik kopyalanamadı";
}
function exportJSON() {
  const out = {questions_version: "__VERSION__", reviewer: S._reviewer || "", exported_at: new Date().toISOString(),
    review_mode: "independent_human_blind_review", results: DATA.map(q => ({question_id: q.qid, ...(S[q.qid] || {})}))};
  const blob = new Blob([JSON.stringify(out, null, 2)], {type: "application/json"}); const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "blind_review_results.json"; a.click();
}
render();
</script></body></html>
"""

if __name__ == "__main__":
    main()
