"""Build a plain-language project summary PDF (raporlar/pdf/PROJE_OZETI_SADE.pdf).

Numbers come from the project's own result files (*_comprehensive_results.json,
novel_analyses_results.json, biological_error_analysis.json). The HTML is
printed to PDF with Microsoft Edge through Playwright.
"""

import json
from html import escape
from pathlib import Path

REPORTS = Path(__file__).resolve().parent
WORK = REPORTS.parent / "work"
OUT_HTML = REPORTS / "PROJE_OZETI_SADE.html"
OUT_PDF = REPORTS / "pdf" / "PROJE_OZETI_SADE.pdf"

C_BASE = "#257de0"   # simple/classical methods
C_FM = "#f47230"     # large pretrained models
C_HARM = "#6a4ce2"   # Harmony
C_GRAY = "#9aa1ab"

TISSUES = [("kang", "Kan (PBMC)"), ("pancreas", "Pankreas"), ("lung", "Akciğer")]
METHODS = [
    ("Log1p + SVD (50D)", "SVD", C_BASE),
    ("HVG + PCA (50D)", "PCA", C_BASE),
    ("Autoencoder (64D)", "Autoencoder", C_BASE),
    ("scGPT", "scGPT", C_FM),
    ("Geneformer V2 104M", "Geneformer", C_FM),
    ("scFoundation", "scFoundation", C_FM),
]
SCBERT = ["scBERT (mean all)", "scBERT (mean detected)", "scBERT (max)"]


def tr(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def load():
    res = {t: json.loads((WORK / f"{t}_2000_comprehensive_results.json").read_text(encoding="utf-8")) for t, _ in TISSUES}
    novel = json.loads((WORK / "novel_analyses_results.json").read_text(encoding="utf-8"))
    return res, novel


def best_sup(r, name):
    c = r["supervised_metrics"][name]["classifiers"]
    k = max(c, key=lambda x: c[x]["macro_f1"])
    return c[k]["macro_f1"], k, c


def hbar(items, vmax=1.0, vmin=0.0, width=330, row=22, label_w=96, digits=2, highlight=None):
    """Horizontal bar chart as inline SVG. items: [(label, value, color)]."""
    h = row * len(items) + 22
    plot_w = width - label_w - 44
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Arial" font-size="11">']
    for g in (0.25, 0.5, 0.75, 1.0):
        v = vmin + (vmax - vmin) * g
        x = label_w + plot_w * g
        out.append(f'<line x1="{x:.1f}" y1="2" x2="{x:.1f}" y2="{h - 18}" stroke="#e6e8ec"/>')
        out.append(f'<text x="{x:.1f}" y="{h - 5}" text-anchor="middle" fill="#8a9099" font-size="9.5">{tr(v, 2 if vmax <= 1 else 0)}</text>')
    out.append(f'<line x1="{label_w}" y1="2" x2="{label_w}" y2="{h - 18}" stroke="#c9cdd3"/>')
    for i, (lab, val, col) in enumerate(items):
        y = 4 + i * row
        w = max(0.0, (val - vmin) / (vmax - vmin)) * plot_w
        bold = ' font-weight="700"' if highlight and lab == highlight else ""
        out.append(f'<text x="{label_w - 6}" y="{y + 12}" text-anchor="end" fill="#2b3036"{bold}>{escape(lab)}</text>')
        out.append(f'<rect x="{label_w}" y="{y + 2}" width="{w:.1f}" height="{row - 8}" rx="3" fill="{col}"/>')
        out.append(f'<text x="{label_w + w + 4:.1f}" y="{y + 12}" fill="#2b3036"{bold}>{tr(val, digits)}</text>')
    out.append("</svg>")
    return "".join(out)


def legend():
    return (f'<div class="legend"><span><i style="background:{C_BASE}"></i>Basit / klasik yöntem</span>'
            f'<span><i style="background:{C_FM}"></i>Büyük hazır model</span>'
            f'<span><i style="background:{C_HARM}"></i>Harmony (grup farkı düzeltici)</span>'
            f'<span><i style="background:{C_GRAY}"></i>scBERT</span></div>')


def build():
    res, novel = load()

    # ---------- Test 1: classification charts per tissue
    cls_charts = []
    for t, tname in TISSUES:
        r = res[t]
        items = [(short, best_sup(r, name)[0], col) for name, short, col in METHODS]
        sb = max(best_sup(r, n)[0] for n in SCBERT)
        items.append(("scBERT", sb, C_GRAY))
        items.sort(key=lambda x: -x[1])
        top = items[0][0]
        cls_charts.append(f'<div class="chart"><h4>{tname}</h4>{hbar(items, width=230, label_w=78, highlight=top)}</div>')

    # ---------- rare classes in lung
    lung = res["lung"]
    def rare(name):
        _, k, c = best_sup(lung, name)
        return c[k]["rare_class_mean_f1"]

    rare_items = [(short, rare(name), col) for name, short, col in METHODS]
    rare_items.sort(key=lambda x: -x[1])

    # ---------- kNN vs best for Geneformer
    gf_rows = ""
    for t, tname in TISSUES:
        best, k, c = best_sup(res[t], "Geneformer V2 104M")
        gf_rows += f"<tr><td>{tname}</td><td class='n'>{tr(c['kNN-5']['macro_f1'])}</td><td class='n'><b>{tr(best)}</b> ({k})</td></tr>"

    # ---------- Test 2: scIB per tissue
    clu_charts = []
    for t, tname in TISSUES:
        u = res[t]["unsupervised_and_bio_metrics"]
        items = [(short, u[name]["overall_scib"], col) for name, short, col in METHODS]
        items.append(("Harmony", u["Harmony (HVG+PCA)"]["overall_scib"], C_HARM))
        items.append(("scBERT", max(u[n]["overall_scib"] for n in SCBERT), C_GRAY))
        items.sort(key=lambda x: -x[1])
        clu_charts.append(f'<div class="chart"><h4>{tname}</h4>{hbar(items, vmax=0.8, width=230, label_w=70, highlight=items[0][0])}</div>')

    # ---------- Test 3: fusion
    fus_rows = ""
    fus = novel["fusion_analysis"]
    for t, tname in TISSUES:
        single = max(best_sup(res[t], n)[0] for n in ("scGPT", "Geneformer V2 104M", "scFoundation"))
        f = fus[f"{t}_2000"]
        bk = max(f, key=lambda k: f[k]["macro_f1"])
        fv = f[bk]["macro_f1"]
        name = "3 model, ağırlıklı" if bk == "Learnable Weighted Fusion (3 FMs)" else ("Autoencoder + 3 model, ağırlıklı" if "AE + 3" in bk else bk)
        fus_rows += f"<tr><td>{tname}</td><td class='n'>{tr(single)}</td><td class='n'><b>{tr(fv)}</b></td><td>{name}</td><td class='n up'>+{tr((fv - single) * 100, 1)} puan</td></tr>"
    lw = fus["lung_2000"]["Learnable Weighted Fusion (3 FMs)"].get("mean_learned_weights")

    # ---------- Test 4: low data (LogReg)
    stress = novel["low_data_stress_test"]
    def s(tissue, m, f):
        for r in stress:
            if r["tissue"] == tissue and r["method"] == m and abs(r["train_fraction"] - f) < 1e-9:
                return r["logreg_macro_f1_mean"]
    low_rows = ""
    for m, short in (("Autoencoder (64D)", "Autoencoder"), ("scGPT", "scGPT"), ("Geneformer V2 104M", "Geneformer"), ("scFoundation", "scFoundation")):
        low_rows += (f"<tr><td>{short}</td>"
                     f"<td class='n'>{tr(s('lung_2000', m, 0.1))}</td><td class='n'>{tr(s('lung_2000', m, 1.0))}</td>"
                     f"<td class='n'>{tr(s('pancreas_2000', m, 0.1))}</td><td class='n'>{tr(s('pancreas_2000', m, 1.0))}</td></tr>")

    # ---------- Test 5: cross condition
    cc = novel["kang_cross_condition_shift"]
    cc_items = []
    for m, short, col in (("Autoencoder (64D)", "Autoencoder", C_BASE), ("scGPT", "scGPT", C_FM), ("Geneformer V2 104M", "Geneformer", C_FM), ("scFoundation", "scFoundation", C_FM)):
        rows = [r for r in cc if r["method"] == m]
        if rows:
            best = sum(max(r["logreg_macro_f1"], r["knn5_macro_f1"]) for r in rows) / len(rows)
            cc_items.append((short, best, col))
    cc_items.sort(key=lambda x: -x[1])
    cc_chart = hbar(cc_items, width=420, label_w=100, highlight=cc_items[0][0])

    # ---------- Test 6: biological errors
    bio = json.loads((WORK / "biological_error_analysis.json").read_text(encoding="utf-8"))
    k = bio["kang_2000"]
    mg = k["marker_gradient"]
    def grad(gene):
        v = list(mg[gene].values())
        return f"<tr><td><b>{gene}</b></td><td class='n'>{tr(v[0])}</td><td class='n'>{tr(v[1])}</td><td class='n'>{tr(v[2])}</td></tr>"
    bio_rows = "".join(grad(g) for g in ("CD3D", "CD2", "TYROBP", "GNLY") if g in mg)

    html = TEMPLATE.format(
        legend=legend(),
        cls_charts="".join(cls_charts),
        rare_chart=hbar(rare_items, width=420, label_w=100, highlight=rare_items[0][0]),
        gf_rows=gf_rows,
        clu_charts="".join(clu_charts),
        fus_rows=fus_rows,
        lw=", ".join(f"{n} %{round(w * 100)}" for n, w in zip(["scGPT", "Geneformer", "scFoundation"], lw)) if lw else "",
        low_rows=low_rows,
        cc_chart=cc_chart,
        bio_rows=bio_rows,
        bio_pair=escape(k["focus_pair"]),
    )
    OUT_HTML.write_text(html, encoding="utf-8")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        page.goto(OUT_HTML.as_uri())
        page.pdf(
            path=str(OUT_PDF), format="A4", print_background=True,
            margin={"top": "16mm", "bottom": "16mm", "left": "15mm", "right": "15mm"},
            display_header_footer=True,
            header_template="<div></div>",
            footer_template='<div style="font-size:8px;color:#8a9099;width:100%;text-align:center;font-family:Segoe UI,Arial">Tek Hücre RNA Temsil Karşılaştırması — sade özet · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
        )
        browser.close()
    print(OUT_PDF)


TEMPLATE = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>Proje Özeti — Sade Anlatım</title>
<style>
  @page {{ size: A4; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1d2126; font-size: 11.3pt; line-height: 1.5; margin: 0; }}
  h1 {{ font-size: 25pt; margin: 0 0 6px; line-height: 1.2; }}
  h2 {{ font-size: 16pt; margin: 0 0 10px; color: #12355f; border-bottom: 2px solid #e3e8ef; padding-bottom: 4px; }}
  h3 {{ font-size: 12.5pt; margin: 16px 0 6px; color: #12355f; }}
  h4 {{ font-size: 10.5pt; margin: 0 0 4px; color: #444b55; }}
  p {{ margin: 0 0 8px; }}
  section {{ page-break-inside: avoid; margin-bottom: 18px; }}
  .page {{ page-break-before: always; }}
  .cover {{ padding: 60px 10px 10px; }}
  .cover .sub {{ font-size: 13pt; color: #4b535d; margin-bottom: 26px; }}
  .cover .team {{ color: #4b535d; font-size: 10.5pt; margin-top: 30px; }}
  .box {{ background: #f4f7fb; border-left: 4px solid #257de0; border-radius: 6px; padding: 10px 14px; margin: 10px 0; }}
  .box.orange {{ border-left-color: #f47230; background: #fdf5f0; }}
  .box.green {{ border-left-color: #0aac23; background: #f1faf2; }}
  .box b.t {{ display: block; margin-bottom: 3px; }}
  .q {{ font-size: 14pt; font-weight: 600; color: #12355f; background: #eef4fc; border-radius: 8px; padding: 12px 16px; margin: 12px 0 16px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 10.2pt; margin: 6px 0 10px; }}
  th, td {{ border-bottom: 1px solid #e3e6ea; padding: 5px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #f1f3f6; font-weight: 600; color: #3d444d; }}
  td.n {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
  td.up {{ color: #006c10; font-weight: 600; }}
  .grid3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
  .chart {{ border: 1px solid #e3e6ea; border-radius: 8px; padding: 8px 8px 2px; }}
  .legend {{ display: flex; gap: 16px; font-size: 9.5pt; color: #4b535d; margin: 4px 0 8px; flex-wrap: wrap; }}
  .legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; }}
  .diagram {{ display: flex; align-items: stretch; gap: 6px; margin: 12px 0; }}
  .diagram > div {{ flex: 1; border-radius: 8px; padding: 8px 10px; font-size: 9.6pt; display: flex; flex-direction: column; gap: 2px; }}
  .diagram b {{ color: #12355f; font-size: 10.5pt; }}
  .diagram em {{ align-self: center; font-style: normal; color: #8a9099; font-size: 15pt; }}
  .diagram .d1 {{ background: #f1f3f6; }} .diagram .d2 {{ background: #eef4fc; }} .diagram .d3 {{ background: #fdf1ea; }} .diagram .d4 {{ background: #eef8f0; }}
  .mono {{ font-family: Consolas, monospace; font-size: 8.8pt; color: #4b535d; }}
  .flow {{ display: flex; align-items: stretch; gap: 6px; margin: 10px 0 14px; }}
  .flow div {{ flex: 1; background: #f4f7fb; border: 1px solid #dfe6ef; border-radius: 8px; padding: 8px 10px; font-size: 9.8pt; }}
  .flow div b {{ display: block; color: #12355f; margin-bottom: 2px; }}
  .flow span {{ align-self: center; color: #8a9099; font-size: 14pt; }}
  .card {{ border: 1px solid #e3e6ea; border-radius: 8px; padding: 10px 12px; }}
  .card b {{ color: #12355f; }}
  ul {{ margin: 4px 0 8px; padding-left: 20px; }}
  li {{ margin-bottom: 3px; }}
  .small {{ font-size: 9.5pt; color: #5b636d; }}
  .test-tag {{ display: inline-block; background: #12355f; color: #fff; border-radius: 4px; padding: 1px 8px; font-size: 9.5pt; margin-right: 6px; }}
</style></head><body>

<div class="cover">
  <h1>Tek Hücre RNA Verisinde<br>Hücreleri Sayılarla Özetlemek</h1>
  <div class="sub">Büyük hazır yapay zekâ modelleri mi, basit klasik yöntemler mi daha iyi?<br>Projenin sade dille özeti</div>
  <div class="q">Kısaca: Hücreleri tanımak için büyük yapay zekâ modelleri her zaman en iyisi değil. Hangi yöntemin kazandığı dokuya ve yapılan işe göre değişiyor.</div>

  <h3>Bu belgede ne var?</h3>
  <ul>
    <li><b>Projenin mantığı:</b> Ne soruyoruz, neden önemli?</li>
    <li><b>Veri:</b> Hangi dokular kullanıldı?</li>
    <li><b>Yöntemler:</b> Hangi modeller ve klasik yöntemler denendi?</li>
    <li><b>Testler:</b> Yöntemler hangi sınavlarla karşılaştırıldı?</li>
    <li><b>Sonuçlar:</b> Her testte kim kazandı ve bu ne anlama geliyor?</li>
    <li><b>Genel sonuç ve sınırlamalar</b></li>
  </ul>
  <div class="team">Yıldız Teknik Üniversitesi · Bilgisayar Mühendisliği Bölümü<br>Bitirme Çalışması — Mehmet Çelebi, Mustafa Dane</div>
</div>

<div class="page">
<section>
  <h2>1. Projenin mantığı</h2>
  <p><b>Tek hücre RNA dizileme</b>, bir dokudaki binlerce hücrenin her birinde hangi genlerin ne kadar çalıştığını ölçen bir tekniktir. Sonuçta her hücre için <b>on binlerce sayıdan</b> oluşan uzun bir liste elde edilir (her gen için bir sayı).</p>
  <p>Bu kadar uzun listelerle çalışmak zordur. Bu yüzden her hücre, onu iyi anlatan <b>kısa bir sayı dizisine</b> çevrilir. Buna <b>temsil</b> (İngilizcesi <i>embedding</i>) denir. Bir insanı binlerce bilgi yerine “boy, yaş, meslek” gibi birkaç özellikle anlatmaya benzer.</p>
  <div class="box"><b class="t">İyi bir temsil ne yapmalı?</b>
    Aynı tipteki hücreleri (ör. iki bağışıklık hücresi) birbirine yakın, farklı tipleri uzak göstermeli. Hücrenin hangi kişiden veya hangi laboratuvar cihazından geldiği gibi <b>önemsiz farkları</b> ise göz ardı etmeli.</div>
  <div class="diagram">
    <div class="d1"><b>1 hücre</b><span>bir dokudan alınan tek bir hücre</span></div><em>→</em>
    <div class="d2"><b>~20.000 gen sayısı</b><span class="mono">CD3D: 12 · GNLY: 0 · MS4A1: 3 · …</span></div><em>→</em>
    <div class="d3"><b>Temsil</b><span class="mono">[0,21 · −1,4 · 0,07 · … ]</span><span>50–3.000 sayı</span></div><em>→</em>
    <div class="d4"><b>Kullanım</b><span>hücre tipini tahmin etme, benzer hücreleri gruplama</span></div>
  </div>
  <p>Son yıllarda milyonlarca hücreyle önceden eğitilmiş <b>büyük yapay zekâ modelleri</b> (“foundation model”) çıktı. Bunlar dildeki ChatGPT benzeri modellerin hücre dünyasındaki karşılığı gibi düşünülebilir. Bu modellerin klasik ve basit yöntemlerden daha iyi olduğu iddia ediliyor.</p>
  <div class="q">Projenin sorusu: Bu büyük modellerin ürettiği temsiller, basit klasik yöntemlerden gerçekten daha mı iyi? Hangi durumda hangisi tercih edilmeli?</div>
</section>


</div>

<div class="page">
<section>
  <h2>2. Kullanılan veri</h2>
  <p>Sonuçların tek bir veriye bağlı olmaması için <b>üç farklı dokudan</b> herkese açık veri kullanıldı. Bilgisayarın ekran kartına sığması için her birinden <b>2.000 hücre</b> seçildi. Seçim yapılırken hücre tiplerinin ve kişilerin oranları korundu.</p>
  <table>
    <tr><th>Doku</th><th>Kaynak</th><th>Hücre tipi</th><th>Kişi / grup</th><th>Neden seçildi?</th></tr>
    <tr><td><b>Kan (PBMC)</b></td><td>Kang ve ark. 2018</td><td class="n">7</td><td>8 kişi</td><td>Hücrelerin yarısı bir ilaçla (interferon) uyarılmış; “durum değişimi” testi için uygun.</td></tr>
    <tr><td><b>Pankreas</b></td><td>scIB karşılaştırma verisi</td><td class="n">10</td><td>9 farklı ölçüm teknolojisi</td><td>Cihazlar arası fark çok büyük; teknik farkları ayıklama yeteneğini zorlar.</td></tr>
    <tr><td><b>Akciğer</b></td><td>CZ CELLxGENE</td><td class="n">9</td><td>12 kişi</td><td>Çok az örneği olan (nadir) hücre tipleri içerir.</td></tr>
  </table>
</section>

<section>
  <h2>3. Karşılaştırılan yöntemler</h2>
  <div class="grid2">
    <div class="card">
      <b>A) Basit / klasik yöntemler</b>
      <ul class="small" style="font-size:10pt;color:#1d2126">
        <li><b>SVD</b> ve <b>PCA:</b> Verideki en önemli eğilimleri bulup hücreyi 50 sayıya indiren klasik matematiksel yöntemler.</li>
        <li><b>Autoencoder:</b> Hücreyi 64 sayıya sıkıştırıp geri açmayı öğrenen küçük bir sinir ağı. Bu projede biz eğittik.</li>
        <li><b>Harmony:</b> PCA sonucundaki kişi/cihaz farklarını özel olarak düzelten yöntem. Sadece gruplama testinde kullanıldı.</li>
      </ul>
    </div>
    <div class="card">
      <b>B) Büyük hazır yapay zekâ modelleri</b>
      <ul class="small" style="font-size:10pt;color:#1d2126">
        <li><b>scGPT:</b> 33 milyon hücreyle eğitilmiş. Hücreyi 512 sayıyla anlatır.</li>
        <li><b>Geneformer:</b> Genleri “en çok çalışandan en aza” sıralayarak okur. 768 sayı üretir.</li>
        <li><b>scFoundation:</b> 19.264 genin tamamına bakan büyük model. 3.072 sayı üretir.</li>
        <li><b>scBERT:</b> Daha eski bir model. Asıl olarak ek eğitimle kullanılmak üzere tasarlanmış.</li>
      </ul>
    </div>
  </div>
  <div class="box orange"><b class="t">Önemli adalet kuralı</b>
    Her model, kendi geliştiricilerinin önerdiği şekilde hazırlanmış veriyle çalıştırıldı. Hazır modeller ek eğitim yapılmadan, olduğu gibi kullanıldı. Basit yöntemler ise test edilen kişinin verisini eğitim sırasında hiç görmedi.</div>
</section>

</div>
<div class="page">
<section>
  <h3>Okurken bilinmesi gereken birkaç kavram</h3>
  <table>
    <tr><th style="width:24%">Kavram</th><th>Anlamı</th></tr>
    <tr><td><b>Hücre tipi</b></td><td>Hücrenin türü; ör. T hücresi, B hücresi, akciğer hava kesesi hücresi. Tahmin etmeye çalıştığımız etiket budur.</td></tr>
    <tr><td><b>Donör / batch</b></td><td>Hücrenin geldiği kişi veya ölçümün yapıldığı cihaz/laboratuvar. Biyolojik değil, teknik bir farktır; iyi bir yöntem bundan etkilenmemeli.</td></tr>
    <tr><td><b>Temsil (embedding)</b></td><td>Hücreyi özetleyen kısa sayı dizisi (ör. 50 veya 768 sayı).</td></tr>
    <tr><td><b>Hazır (foundation) model</b></td><td>Çok büyük veriyle önceden eğitilmiş yapay zekâ modeli. Bu projede yeniden eğitilmedi, olduğu gibi kullanıldı.</td></tr>
    <tr><td><b>Makro F1 puanı</b></td><td>0 ile 1 arası başarı puanı. 1 = kusursuz. Her hücre tipini eşit önemde sayar; böylece az sayıdaki (nadir) hücre tipleri de hesaba katılır.</td></tr>
  </table>
</section>

<section>
  <h3>Karşılaştırma nasıl yapıldı?</h3>
  <div class="flow">
    <div><b>1. Veri</b>Hücre × gen sayım tablosu</div><span>→</span>
    <div><b>2. Temsil</b>Her yöntem her hücreyi kısa bir sayı dizisine çevirir</div><span>→</span>
    <div><b>3. Testler</b>Aynı 6 test her temsile uygulanır</div><span>→</span>
    <div><b>4. Puan</b>Kim, hangi testte, hangi dokuda kazandı?</div>
  </div>
  <table>
    <tr><th style="width:30%">Test</th><th>Ne soruyor?</th></tr>
    <tr><td><span class="test-tag">1</span><b>Hücre tipi tahmini</b></td><td>Hiç görülmemiş bir kişinin hücrelerinin tipini doğru tahmin edebiliyor mu?</td></tr>
    <tr><td><span class="test-tag">2</span><b>Gruplama ve karıştırma</b></td><td>Etiket kullanmadan aynı tip hücreler bir araya geliyor mu, farklı kişiler/cihazlar karışıyor mu?</td></tr>
    <tr><td><span class="test-tag">3</span><b>Birleştirme (füzyon)</b></td><td>Birden çok modeli birleştirmek tek modelden daha mı iyi?</td></tr>
    <tr><td><span class="test-tag">4</span><b>Az veri</b></td><td>Eğitim için az etiketli hücre olduğunda ne oluyor?</td></tr>
    <tr><td><span class="test-tag">5</span><b>Durum değişimi</b></td><td>İlaçsız hücrelerle öğrenip ilaç verilmiş hücreleri tanıyabiliyor mu?</td></tr>
    <tr><td><span class="test-tag">6</span><b>Hatalar mantıklı mı?</b></td><td>Yapılan hatalar biyolojik olarak açıklanabiliyor mu?</td></tr>
  </table>
</section>
</div>

<div class="page">
<section>
  <h2><span class="test-tag">TEST 1</span>Hücre tipi tahmini</h2>
  <p><b>Nasıl yapıldı?</b> Her seferinde bir kişinin hücreleri tamamen ayrıldı. Diğer kişilerin hücreleriyle bir sınıflandırıcı eğitildi, sonra ayrılan kişinin hücreleri tahmin edildi. Bu, gerçek hayattaki “yeni bir hastanın verisi geldi” durumunu taklit eder. Her temsil, sonucun tek bir sınıflandırıcıya bağlı olmaması için <b>4 farklı sınıflandırıcıyla</b> (kNN, Lojistik Regresyon, SVM, küçük sinir ağı) denendi. Grafikte her yöntemin en iyi puanı var.</p>
  {legend}
  <div class="grid3">{cls_charts}</div>
  <div class="box green"><b class="t">Ne anlama geliyor?</b>
    <ul style="margin:0">
      <li><b>Kanda</b> ilk sıralar birbirine çok yakın: en basit yöntem (SVD) bile büyük modeller kadar iyi.</li>
      <li><b>Pankreasta</b> basit yöntemler önde. Hazır modellerden yalnızca scFoundation onlara yaklaşıyor.</li>
      <li><b>Akciğerde</b> büyük modeller açıkça önde, basit yöntemleri yaklaşık 8–13 puan geçiyorlar.</li>
      <li><b>scBERT</b> her dokuda zayıf, çünkü ek eğitim yapılmadan kullanıldı.</li>
    </ul></div>
</section>
<section>
  <div class="grid2">
    <div>
      <h3>Akciğerdeki farkın sebebi: nadir hücreler</h3>
      <p class="small">En az örneği olan 2 hücre tipindeki ortalama başarı. Basit yöntemler bu hücreleri neredeyse hiç tanıyamıyor; büyük modeller ise tanıyabiliyor.</p>
      {rare_chart}
    </div>
    <div>
      <h3>Tek sınıflandırıcıya bakmak yanıltır</h3>
      <p class="small">Geneformer, en basit sınıflandırıcı (kNN) ile zayıf görünüyor. Uygun sınıflandırıcıyla ise en iyiler arasına çıkıyor.</p>
      <table><tr><th>Doku</th><th>kNN ile</th><th>En iyi sınıflandırıcıyla</th></tr>{gf_rows}</table>
    </div>
  </div>
</section>
</div>

<div class="page">
<section>
  <h2><span class="test-tag">TEST 2</span>Gruplama ve karıştırma</h2>
  <p><b>Nasıl yapıldı?</b> Bu testte etiket kullanılmadı. İki şeye bakıldı: (1) Aynı tipteki hücreler kendiliğinden bir araya geliyor mu (<b>biyolojiyi koruma</b>)? (2) Farklı kişi ve cihazlardan gelen hücreler birbirine karışıyor mu (<b>teknik farkı silme</b>)? İkisi birleştirilip literatürde yaygın kullanılan <b>scIB genel puanı</b> hesaplandı (0–1, yüksek = iyi).</p>
  {legend}
  <div class="grid3">{clu_charts}</div>
  <div class="box green"><b class="t">Ne anlama geliyor?</b>
    Gruplamada <b>büyük modellerin belirgin bir üstünlüğü yok</b>. Pankreas ve akciğerde en iyisi, bu iş için özel tasarlanmış basit yöntem <b>Harmony</b>. Kanda SVD ve Harmony en üstte. Pankreasta küçük Autoencoder bile tüm hazır modelleri geçiyor. Bu bulgu, yakın zamandaki bilimsel çalışmalarla (Kedzierska ve ark., 2025) uyumlu.</div>
</section>

<section>
  <h2><span class="test-tag">TEST 3</span>Modelleri birleştirmek (füzyon)</h2>
  <p><b>Nasıl yapıldı?</b> Üç büyük modelin temsilleri birleştirildi. Ayrıca her modelin ne kadar söz sahibi olacağını kendisi öğrenen küçük bir ağ kuruldu (“ağırlıklı füzyon”).</p>
  <table><tr><th>Doku</th><th>En iyi tek model</th><th>En iyi birleşim</th><th>Birleşim türü</th><th>Kazanç</th></tr>{fus_rows}</table>
  <div class="box green"><b class="t">Ne anlama geliyor?</b>
    Modelleri birleştirmek <b>her dokuda tek modelden daha iyi</b> sonuç verdi. En büyük kazanç zor doku olan akciğerde (+5 puan). Akciğerde modellerin öğrenilen katkı payları birbirine yakın: {lw}. Yani modeller birbirini tamamlıyor.</div>
</section>
</div>

<div class="page">
<section>
  <h2><span class="test-tag">TEST 4</span>Az veriyle öğrenme</h2>
  <p><b>Nasıl yapıldı?</b> Sınıflandırıcı eğitilirken etiketli hücrelerin yalnızca <b>%10</b>'u kullanıldı ve sonuç tüm verinin (%100) kullanıldığı durumla karşılaştırıldı. Gerçek hayatta etiketli veri pahalıdır, bu yüzden bu durum önemlidir. Sonuçlar 3 tekrarın ortalamasıdır.</p>
  <table>
    <tr><th>Yöntem</th><th>Akciğer %10</th><th>Akciğer %100</th><th>Pankreas %10</th><th>Pankreas %100</th></tr>
    {low_rows}
  </table>
  <div class="box green"><b class="t">Ne anlama geliyor?</b>
    Akciğerde büyük modeller verinin yalnızca %10'uyla bile, tüm veriyle eğitilmiş Autoencoder'dan daha iyi sonuç veriyor. Pankreasta ise Autoencoder az veride scGPT ve Geneformer'dan daha dayanıklı. Az veride en istikrarlı model <b>scFoundation</b>.</div>
</section>

<section>
  <h2><span class="test-tag">TEST 5</span>Durum değişimine dayanıklılık</h2>
  <p><b>Nasıl yapıldı?</b> Kan verisinde hücrelerin bir kısmına bağışıklık sistemini uyaran bir madde (interferon-beta) verilmişti. Model ilaçsız hücrelerle eğitildi, ilaç verilmiş hücrelerle test edildi; sonra aynı şey tersine yapıldı. Grafikte iki yönün ortalama puanı var.</p>
  <div style="max-width:470px">{cc_chart}</div>
  <div class="box green"><b class="t">Ne anlama geliyor?</b>
    Hücrenin durumu değişince basit Autoencoder zorlanıyor. <b>Geneformer</b> ve <b>scFoundation</b> ise hücre tipini durum değişse de yüksek başarıyla tanıyor. Fark yaklaşık 18–27 puan. Büyük modeller burada açıkça daha güçlü.</div>
</section>
</div>

<div class="page">
<section>
  <h2><span class="test-tag">TEST 6</span>Hatalar mantıklı mı?</h2>
  <p><b>Nasıl yapıldı?</b> En çok karıştırılan hücre tipi çifti bulundu. Sonra bu hücrelerde, iki tipi birbirinden ayıran bilinen <b>işaretçi genlere</b> bakıldı.</p>
  <p>Kanda (scFoundation ile) en sık hata: <b>{bio_pair}</b>. Aşağıdaki tabloda bu hücrelerin gen değerleri, doğru tanınan iki grupla karşılaştırılıyor:</p>
  <table>
    <tr><th>Gen</th><th>Doğru tanınan CD8 T</th><th>CD8 T iken NK sanılan</th><th>Doğru tanınan NK</th></tr>
    {bio_rows}
  </table>
  <div class="box green"><b class="t">Ne anlama geliyor?</b>
    Yanlış tanınan hücrelerin değerleri <b>iki grubun tam ortasında</b>. T hücresi genleri azalmış, NK hücresi genleri artmış. Yani model rastgele hata yapmıyor. Bu hücreler biyolojik olarak da iki tip arasındaki geçiş bölgesinde. Akciğerde de benzer bir durum görüldü (AT2 hücresi → damar hücresi).</div>
</section>

</div>
<div class="page">
<section>
  <h2>4. Genel sonuç</h2>
  <div class="q">Tek bir kazanan yok. Büyük yapay zekâ modelleri bazı durumlarda çok daha iyi, bazı durumlarda ise basit yöntemler yeterli, hatta daha iyi.</div>
  <div class="grid2">
    <div class="card"><b>Büyük modeller daha iyi olduğunda</b>
      <ul>
        <li>Nadir hücre tipleri varsa (akciğer)</li>
        <li>Etiketli veri azsa</li>
        <li>Hücrelerin durumu değişiyorsa (ilaç, hastalık)</li>
        <li>Birkaç model birleştirildiğinde</li>
      </ul></div>
    <div class="card"><b>Basit yöntemler yeterli olduğunda</b>
      <ul>
        <li>Hücre tipleri birbirinden kolay ayrılıyorsa (kan, pankreas)</li>
        <li>Amaç gruplamak ve kişi/cihaz farkını silmekse (Harmony en iyisi)</li>
        <li>Hız ve düşük maliyet önemliyse</li>
      </ul></div>
  </div>
  <p style="margin-top:10px">Ayrıca yöntemleri değerlendirirken <b>tek bir sınıflandırıcıya veya tek bir dokuya bakmak yanıltıcıdır</b>. Adil bir karşılaştırma için birden çok test ve birden çok veri gerekir. Bu analizleri kolayca tekrarlamak için projede bir <b>web arayüzü</b> de hazırlandı: veri yüklenir, ön hazırlık otomatik yapılır, testler seçilip çalıştırılır.</p>
</section>

<section>
  <h3>Sınırlamalar</h3>
  <ul class="small" style="font-size:10pt;color:#1d2126">
    <li>Her dokudan 2.000 hücre kullanıldı. Daha büyük veride sonuçlar değişebilir.</li>
    <li>Büyük modeller ek eğitim yapılmadan kullanıldı. Ek eğitimle (özellikle scBERT) daha iyi sonuç verebilirler.</li>
    <li>Rastgeleliğe bağlı bazı sonuçlar (füzyon, Autoencoder) farklı denemelerde küçük farklar gösterebilir.</li>
  </ul>
</section>


</div>

</body></html>
"""

if __name__ == "__main__":
    build()
