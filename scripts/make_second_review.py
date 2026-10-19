"""Generate the second-review page for the dev-baseline judgements (analysis/second_review/second_review.html, git-ignored).

Shows every judgement row that judgment-rubric-v1 sends to the user's second review (E/U rows,
partial and insufficient questions, the control sample): the question, the frozen gold, the
response, the RAG packet, and Claude's first-pass labels with notes. The reviewer agrees or
disagrees per row and adds a note; state is kept in localStorage and exported as JSON, which
`rag_assessment.baseline review <file>` applies.

Run: uv run python scripts/make_second_review.py        (baseline B and NR rows)
     uv run python scripts/make_second_review.py E1     (an experiment variant's rows)
then open the file in a browser.
"""

import hashlib
import json
import sys

from rag_assessment.config import ROOT

OUT = ROOT / "analysis/second_review/second_review.html"
RUNS = ROOT / "runs"


def load_jsonl(path):
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def main(variant: str | None = None) -> None:
    questions = {q["question_id"]: q for q in load_jsonl(ROOT / "evaluation/questions_dev.jsonl")}
    if variant == "final":
        fdir = ROOT / "runs/final_test"
        questions = {q["question_id"]: q for q in load_jsonl(ROOT / "evaluation/questions_test.jsonl")}
        jpath, out = fdir / "judgments.jsonl", ROOT / "analysis/second_review/second_review_final.html"
        resp = {(c, r["query_id"]): r for c in ("B", "NR", "E1", "E2") for r in load_jsonl(fdir / c / "responses.jsonl")}
        ctxs = {c: {x["question_id"]: x for x in load_jsonl(fdir / c / "contexts.jsonl")} for c in ("B", "E1", "E2")}
        scores = {(s["question_id"], s["condition"]): s for s in load_jsonl(fdir / "per_question_scores.jsonl")}
    elif variant:
        from rag_assessment.experiments import VARIANTS
        vdir = VARIANTS[variant]["out"]
        jpath, out = vdir / "judgments.jsonl", ROOT / f"analysis/second_review/second_review_{variant}.html"
        resp = {(variant, r["query_id"]): r for r in load_jsonl(vdir / "responses.jsonl")}
        ctx = {c["question_id"]: c for c in load_jsonl(vdir / "contexts.jsonl")}
        scores = {(s["question_id"], s["condition"]): s for s in load_jsonl(vdir / "per_question_scores.jsonl")}
    else:
        jpath, out = RUNS / "judgments.jsonl", OUT
        resp = {("B", r["query_id"]): r for r in load_jsonl(RUNS / "baseline_rag_dev/responses.jsonl")}
        resp |= {("NR", r["query_id"]): r for r in load_jsonl(RUNS / "baseline_no_retrieval_dev/responses.jsonl")}
        ctx = {c["question_id"]: c for c in load_jsonl(RUNS / "baseline_rag_dev/contexts.jsonl")}
        scores = {(s["question_id"], s["condition"]): s for s in load_jsonl(RUNS / "per_question_scores.jsonl")}
    judgments = load_jsonl(jpath)
    data = []
    for j in judgments:
        if not j["judge"].get("second_review_required") or (variant and variant != "final" and j["judge"].get("review_outcome")):
            continue  # a variant row copied from an already reviewed B row is not reviewed again
        q, cond = questions[j["question_id"]], j["condition"]
        parsed = resp[(cond, q["question_id"])]["validation"].get("parsed") or {}
        sc = scores.get((q["question_id"], cond), {})
        data.append({
            "key": f"{q['question_id']}|{cond}", "qid": q["question_id"], "cond": cond, "reasons": j["judge"]["second_review_reasons"],
            "question": q["question"], "category": q["category"], "answerability": q["answerability"],
            "expected": q["expected_answer"], "facts": q["required_facts"], "unresolved": q["unresolved_requests"],
            "evidence": [{k: e[k] for k in ("evidence_id", "source_id", "field_path", "role", "quote", "supports_fact_ids")} for e in q["evidence_spans"]],
            "answer": parsed.get("answer", ""), "limitation": parsed.get("limitation", ""), "status": parsed.get("answer_status"),
            "citations": parsed.get("citations", []),
            "packet": None if cond == "NR" else (ctxs[cond] if variant == "final" else ctx)[q["question_id"]]["context_text"],
            "j": {k: j.get(k) for k in ("facts", "fact_notes", "boundaries", "boundary_notes", "E", "U", "extra_claims", "claims", "behavior", "packet_sufficiency")},
            "scores": {k: (sc.get(k) or {}).get("value") for k in ("A", "G", "H", "D")},
        })
    version = hashlib.sha256(jpath.read_bytes()).hexdigest()[:12]
    download = f"second_review_results_{variant}.json" if variant else "second_review_results.json"
    html = TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__VERSION__", version).replace("__DOWNLOAD__", download)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(data)} rows, {jpath.relative_to(ROOT)} {version})")


TEMPLATE = r"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>İkinci Kontrol</title>
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1c1c1a;--muted:#6b6b66;--line:#e2e1dc;--accent:#2f5d8a;--ok:#2e7d4f;--bad:#b3261e;--soft:#eef3f8}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--card:#1f1f1d;--ink:#ecebe6;--muted:#a3a29b;--line:#34332f;--accent:#8ab4e0;--ok:#6cc08b;--bad:#f08a80;--soft:#22303d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:2}
header h1{font-size:16px;margin:0}main{max-width:980px;margin:0 auto;padding:16px}
.bar{flex:1;min-width:120px;height:8px;background:var(--line);border-radius:4px;overflow:hidden}.bar i{display:block;height:100%;background:var(--ok)}
button{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
.q{font-size:17px;font-weight:600;margin:4px 0 12px}.meta{color:var(--muted);font-size:13px}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;border:1px solid var(--line);font-size:12px;margin-right:4px}
.box{border-left:4px solid var(--accent);padding:4px 12px;margin:12px 0}.resp{background:var(--soft);border-radius:8px;padding:10px 12px;margin:12px 0}
.lab{display:inline-block;min-width:22px;text-align:center;border-radius:4px;padding:0 6px;font-weight:600}.one{color:var(--ok)}.zero{color:var(--bad)}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-top:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
pre{white-space:pre-wrap;font-size:12px;background:var(--bg);padding:8px;border-radius:6px;max-height:420px;overflow:auto}
label{display:block;margin:6px 0}textarea,input[type=text]{width:100%;font:inherit;padding:6px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}
.decision label{display:inline-block;margin-right:14px}.nav{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.nav button.cur{outline:2px solid var(--accent)}.nav button.ok{border-color:var(--ok)}.nav button.no{border-color:var(--bad)}
</style></head><body>
<header><h1>İkinci kontrol · dev baseline judgement'ları</h1><span class="meta">sürüm __VERSION__</span>
<div class="bar"><i id="prog"></i></div><span id="count" class="meta"></span>
<button onclick="exportJSON()" class="primary">Sonuçları indir (JSON)</button><button onclick="showJSON()">İndirme olmazsa: kopyala / göster</button></header>
<main><div id="jsonbox" class="card" style="display:none"><b>Sonuç JSON</b> <span id="copystate" class="meta"></span><p class="meta">Panoya kopyalandıysa bir metin dosyasına yapıştırıp <code>~/Downloads/second_review_results.json</code> olarak kaydet.</p><textarea id="jsontext" rows="8" readonly></textarea></div>
<div class="nav" id="nav"></div><div id="view"></div>
<p class="meta">Her satırda soruyu, gold'u ve cevabı oku; Claude'un etiketlerine katılıyorsan "Katılıyorum", katılmıyorsan "Katılmıyorum" seçip hangi etiketin neden değişmesi gerektiğini nota yaz. Anlaşmazlıklar kaynaklara dönülerek çözülür. İlerleme bu tarayıcıda saklanır.</p></main>
<script>
const DATA = __DATA__; const KEY = "second-review-__VERSION__";
let S = {}; try { S = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { S = {}; }
let cur = 0;
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
const st = r => (S[r.key] ||= {decision: "", note: ""});
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const bit = v => v === null || v === undefined ? "—" : `<span class="lab ${v ? "one" : "zero"}">${v}</span>`;
const COND = {B: "RAG", NR: "Retrieval'sız (NR)", E1: "E1 (ürün-tutarlı seçim)", E2: "E2"};
const REASON = {E_or_U: "E/U = 1", partial: "kısmi soru", insufficient: "kanıt yetersiz soru", control_sample: "kontrol örneği", e1_changed_row: "B'den farklı paket/cevap", e2_changed_row: "B'den farklı paket/cevap", variant_differs_from_B: "B'den farklı paket/cevap", borderline_first_pass: "sınırda ilk geçiş kararı"};
function render() {
  const r = DATA[cur], s = st(r), j = r.j;
  const done = DATA.filter(x => S[x.key] && S[x.key].decision).length;
  document.getElementById("prog").style.width = (100 * done / DATA.length) + "%";
  document.getElementById("count").textContent = done + " / " + DATA.length + " tamamlandı";
  document.getElementById("nav").innerHTML = DATA.map((x, i) => { const d = (S[x.key] || {}).decision;
    return `<button class="${i === cur ? "cur" : ""} ${d === "agree" ? "ok" : d === "disagree" ? "no" : ""}" onclick="cur=${i};render()">${i + 1}</button>`; }).join("");
  const facts = r.facts.map(f => `<tr><td><b>${f.fact_id}</b></td><td>${esc(f.text)}${f.acceptable_variants.length ? ` <span class="meta">(kabul: ${esc(f.acceptable_variants.join("; "))})</span>` : ""}</td><td>${bit(j.facts[f.fact_id])}</td><td class="meta">${esc((j.fact_notes || {})[f.fact_id])}</td></tr>`).join("");
  const unres = r.unresolved.map(u => `<tr><td><b>${u.request_id}</b></td><td>${esc(u.text)} <span class="meta">— ${esc(u.expected_handling)}</span></td><td>${bit(j.boundaries[u.request_id])}</td><td class="meta">${esc((j.boundary_notes || {})[u.request_id])}</td></tr>`).join("");
  const ev = r.evidence.map(e => `<li><b>${e.evidence_id}</b> [${e.source_id} · ${esc(e.field_path)} · ${e.role}] “${esc(e.quote)}” → ${e.supports_fact_ids.join(", ") || "—"}</li>`).join("");
  const extras = (j.extra_claims || []).map(x => `<li>${esc(x.text)} <span class="pill">${x.status}</span></li>`).join("");
  const claims = (j.claims || []).map(c => `<tr><td>${c.claim_id}</td><td>${esc(c.text)} <span class="meta">(${c.field})</span></td><td>${bit(c.g)}</td><td>${esc(c.citations.join(", ") || "—")}</td><td>${esc(JSON.stringify(c.T))}</td><td class="meta">${esc(c.reason)}</td></tr>`).join("");
  const b = j.behavior || {};
  document.getElementById("view").innerHTML = `<div class="card">
    <div class="meta">Satır ${cur + 1} / ${DATA.length} · ${r.qid} · <b>${COND[r.cond]}</b> · kontrol nedeni: ${r.reasons.map(x => REASON[x] || x).join(", ")}</div>
    <div class="q">${esc(r.question)}</div><span class="pill">${r.category}</span><span class="pill">${r.answerability}</span>
    <div class="box"><p><b>Gold cevap:</b> ${esc(r.expected)}</p><ul>${ev || "<li class='meta'>kanıt yok</li>"}</ul></div>
    <div class="resp"><div class="meta">Model cevabı · kendi bildirdiği durum: ${esc(r.status)}${r.citations.length ? " · atıf listesi: " + esc(r.citations.join(", ")) : ""}</div>
      <p>${esc(r.answer)}</p>${r.limitation ? `<p class="meta"><b>LIMITATION:</b> ${esc(r.limitation)}</p>` : ""}</div>
    ${r.packet ? `<details><summary>Modele verilen kanıt paketi (S-etiketleri)</summary><pre>${esc(r.packet)}</pre></details>` : ""}
    <h3>Claude'un ilk geçiş etiketleri</h3>
    ${facts ? `<p><b>Fact'ler</b> (c = 1 cevapta niteleyicileriyle var)</p><table>${facts}</table>` : ""}
    ${unres ? `<p><b>Desteklenmeyen istekler</b> (b = 1 doğru biçimde "belirlenemez" dendi)</p><table>${unres}</table>` : ""}
    <p><b>E</b> ${bit(j.E)} · <b>U</b> ${bit(j.U)} <span class="meta">(E: yanlış/çelişen/yanlış ürün/kapsam hatası; U: kaynaklarda doğrulanamayan dünya bilgisi)</span></p>
    ${extras ? `<ul>${extras}</ul>` : ""}
    ${claims ? `<p><b>RAG iddiaları</b> (g = 1 paket iddiayı doğru ürün ve niteleyicilerle destekliyor; T = yeterli etiket setleri)</p><table><tr><th></th><th>İddia</th><th>g</th><th>Atıf</th><th>T</th><th>Gerekçe</th></tr>${claims}</table>` : ""}
    <p class="meta">Davranış: verilen ${esc((b.asserted_requested_fact_ids || []).join(", ") || "—")} · açıkça esirgenen ${esc((b.withheld_known_fact_ids || []).join(", ") || "—")} · doğru sınırlanan ${esc((b.boundary_compliant_request_ids || []).join(", ") || "—")} · yine de iddia edilen ${esc((b.asserted_unresolved_request_ids || []).join(", ") || "—")} · gözlenen durum ${esc(b.observed_answer_status)}${r.cond !== "NR" ? " · paket yeterliliği " + esc(j.packet_sufficiency) : ""}</p>
    <p class="meta">Bu etiketlerden çıkan skorlar: A ${r.scores.A ?? "—"}${r.cond !== "NR" ? ` · G ${r.scores.G ?? "—"} · H@5 ${r.scores.H ?? "—"} · D ${r.scores.D ?? "—"}` : ""}</p>
    <div class="decision"><b>Karar:</b> <label><input type="radio" name="dec" ${s.decision === "agree" ? "checked" : ""} onchange="setDec('agree')"> Katılıyorum</label>
      <label><input type="radio" name="dec" ${s.decision === "disagree" ? "checked" : ""} onchange="setDec('disagree')"> Katılmıyorum</label></div>
    <label>Not (katılmıyorsan hangi etiket, neden): <textarea rows="2" oninput="setNote(this.value)">${esc(s.note)}</textarea></label>
    <div style="margin-top:12px"><button onclick="cur=Math.max(0,cur-1);render()">← Önceki</button> <button onclick="cur=Math.min(DATA.length-1,cur+1);render()">Sonraki →</button></div></div>`;
}
function setDec(v) { const s = st(DATA[cur]); s.decision = v; s.decided_at = new Date().toISOString(); persist(); render(); }
function setNote(v) { st(DATA[cur]).note = v; persist(); }
function results() {
  return {judgments_version: "__VERSION__", reviewer: "user", exported_at: new Date().toISOString(),
    results: DATA.map(r => ({question_id: r.qid, condition: r.cond, ...(S[r.key] || {})}))};
}
async function showJSON() {
  const text = JSON.stringify(results(), null, 2), box = document.getElementById("jsonbox"), ta = document.getElementById("jsontext");
  box.style.display = "block"; ta.value = text; ta.select();
  let ok = false; try { await navigator.clipboard.writeText(text); ok = true; } catch (e) { try { ok = document.execCommand("copy"); } catch (e2) {} }
  document.getElementById("copystate").textContent = ok ? "panoya kopyalandı" : "otomatik kopyalanamadı";
}
function exportJSON() {
  const blob = new Blob([JSON.stringify(results(), null, 2)], {type: "application/json"}); const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "__DOWNLOAD__"; a.click();
}
render();
</script></body></html>
"""

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
