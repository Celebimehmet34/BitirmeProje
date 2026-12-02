// Tabs — the project's original analyses (run_novel_analyses.py, analyze_bio_and_costs.py):
// representation fusion, low-data stress test, cross-condition shift, biological error analysis.
import { analysisPage } from "../analysis.js";
import { barChart, lineChart, seriesColor } from "../charts.js";
import { state } from "../state.js";
import { card, checkboxGroup, clear, dataTable, el, fmt, kindBadge, matrixTable, methodPicker, notice, seg, select } from "../ui.js";
import { tile } from "./classification.js";

const supervisedReps = (reps) => Object.keys(reps).filter((n) => reps[n].supervised_ok !== false);
const destroyIn = (node) => node.querySelectorAll("canvas").forEach((c) => Chart.getChart(c)?.destroy());

// =====================================================================
// Fusion
// =====================================================================
const TYPE_LABEL = { single: "Tekil", concat: "Birleştirme (concat)", weighted: "Öğrenilebilir ağırlıklı" };
const TYPE_SLOT = { single: 0, concat: 1, weighted: 2 };

export function renderFusion(view) {
  analysisPage(view, {
    key: "fusion",
    title: "6. Temsil Füzyonu",
    description: "Birden çok temsili birleştirerek tek modelden daha iyi sonuç alınıp alınamayacağını test eder. Değerlendirme yine batch/donör dışarıda bırakılarak (LOGO) LogReg ile yapılır.",
    explain: el("div", {},
      el("div", {}, el("b", {}, "Concat: "), "L2-normalize edilen embedding'ler uç uca eklenir, ardından LogReg eğitilir."),
      el("div", { class: "mt" }, el("b", {}, "Öğrenilebilir ağırlıklı füzyon: "), "Her temsil ortak 128 boyuta yansıtılır; softmax ağırlıklarla toplanıp sınıflandırılır. Öğrenilen ağırlıklar hangi modelin daha çok katkı verdiğini gösterir."),
      el("div", { class: "mt" }, "Autoencoder seçilirse kat dışı (out-of-fold) hesaplanır.")),
    buildForm(container, meta) {
      const reps = meta.representations;
      const fms = Object.keys(reps).filter((n) => reps[n].kind === "foundation" && !/scBERT/.test(n));
      const picker = methodPicker(reps, { supervised: true, initial: fms.length >= 2 ? fms : supervisedReps(reps).slice(0, 3) });
      const strat = checkboxGroup([{ value: "concat", label: "Concat + LogReg" }, { value: "weighted", label: "Öğrenilebilir ağırlıklı" }], ["concat", "weighted"]);
      const singles = el("input", { type: "checkbox", checked: true });
      const epochs = el("input", { type: "number", value: 45, min: 5 });
      const proj = el("input", { type: "number", value: 128, min: 8 });
      container.append(
        el("h4", { class: "mb" }, "Birleştirilecek temsiller (en az 2)"), picker,
        el("h4", { class: "mb mt" }, "Stratejiler"), strat,
        el("label", { class: "check mt" }, singles, "Karşılaştırma için her temsili tek başına da değerlendir"),
        el("div", { class: "field-row mt" }, el("label", { class: "field" }, "Epoch", epochs), el("label", { class: "field" }, "Ortak boyut", proj)));
      return {
        getParams() {
          const components = picker.getSelected();
          if (components.length < 2) throw new Error("Füzyon için en az 2 temsil seçin");
          if (!strat.getSelected().length) throw new Error("Bir strateji seçin");
          return { components, strategies: strat.getSelected(), include_singles: singles.checked, epochs: Number(epochs.value), proj_dim: Number(proj.value) };
        },
      };
    },
    renderResult(container, res) {
      const d = res.data;
      const rows = d.rows.map((r) => ({ ...r, type_label: TYPE_LABEL[r.type] }));
      const singles = rows.filter((r) => r.type === "single");
      const fused = rows.filter((r) => r.type !== "single");
      const bestSingle = singles.length ? singles.reduce((a, b) => (b.macro_f1 > a.macro_f1 ? b : a)) : null;
      const bestFused = fused.length ? fused.reduce((a, b) => (b.macro_f1 > a.macro_f1 ? b : a)) : null;
      const gain = bestSingle && bestFused ? bestFused.macro_f1 - bestSingle.macro_f1 : null;
      container.append(el("div", { class: "tiles" },
        bestSingle ? tile("En iyi tekil", bestSingle.name, `Makro F1 ${fmt.f4(bestSingle.macro_f1)}`) : null,
        bestFused ? tile("En iyi füzyon", TYPE_LABEL[bestFused.type], `Makro F1 ${fmt.f4(bestFused.macro_f1)}`) : null,
        gain != null ? tile("Füzyon kazancı", `${gain >= 0 ? "+" : ""}${fmt.f2(gain * 100)} puan`, gain >= 0 ? "en iyi tekil modele göre" : "füzyon tekil modeli geçemedi") : null));

      const c1 = card("Makro F1 karşılaştırması", "Renk = strateji türü");
      const lg = el("div", { class: "legend" }, Object.entries(TYPE_LABEL).filter(([k]) => rows.some((r) => r.type === k)).map(([k, l]) =>
        el("span", {}, el("span", { class: "sw", style: { background: seriesColor(TYPE_SLOT[k]) } }), l)));
      c1.append(lg);
      const sorted = [...rows].sort((a, b) => b.macro_f1 - a.macro_f1);
      barChart(c1, {
        labels: sorted.map((r) => r.type === "single" ? r.name : TYPE_LABEL[r.type]),
        series: [{ label: "Makro F1", data: sorted.map((r) => r.macro_f1), colors: sorted.map((r) => seriesColor(TYPE_SLOT[r.type])) }],
        horizontal: true, min: Math.max(0, Math.floor((Math.min(...sorted.map((r) => r.macro_f1)) - 0.05) * 10) / 10), max: 1, legend: false,
      });
      const weighted = rows.find((r) => r.type === "weighted");
      const c2 = card("Öğrenilen ağırlıklar", "Ağırlıklı füzyonda her temsilin katlar ortalaması softmax ağırlığı (toplam = 1)");
      if (weighted?.weights) {
        const ws = Object.entries(weighted.weights).sort((a, b) => b[1] - a[1]);
        barChart(c2, { labels: ws.map((w) => w[0]), series: [{ label: "Ağırlık", data: ws.map((w) => w[1]) }], horizontal: true, min: 0, max: Math.max(0.5, ...ws.map((w) => w[1])), legend: false });
      } else c2.append(el("div", { class: "empty" }, "Ağırlıklı füzyon çalıştırılmadı."));
      container.append(el("div", { class: "grid cols-2" }, c1, c2));
      container.append(card("Sonuç tablosu", null, dataTable([
        { key: "name", label: "Strateji / temsil" },
        { key: "type_label", label: "Tür" },
        { key: "dim", label: "Boyut", num: true },
        { key: "macro_f1", label: "Makro F1", num: true, fmt: fmt.f4, heat: "col", best: "max" },
        { key: "accuracy", label: "Doğruluk", num: true, fmt: fmt.f4, heat: "col", best: "max" },
        { key: "balanced_accuracy", label: "Dengeli doğruluk", num: true, fmt: fmt.f4, heat: "col", best: "max" },
      ], rows, { sortKey: "macro_f1", filename: "fuzyon.csv" })));
    },
  });
}

// =====================================================================
// Low-data stress test
// =====================================================================
export function renderLowData(view) {
  analysisPage(view, {
    key: "low_data",
    title: "7. Az Veri Stres Testi",
    description: "Her katta eğitim hücrelerinin yalnızca bir kısmı (sınıf oranları korunarak) kullanılır; test batch'i tam kalır. Etiketli veri az olduğunda hangi temsilin daha dayanıklı olduğunu gösterir.",
    explain: el("div", {}, "Her oran birden çok rastgele tohumla tekrarlanır; grafikte ortalama, tabloda ± standart sapma verilir. Taban yöntemler etiketsiz tüm-veri temsilleriyle girer (projedeki analizle aynı)."),
    buildForm(container, meta) {
      const reps = meta.representations;
      const initial = supervisedReps(reps).filter((n) => /Autoencoder|scGPT|Geneformer|scFoundation|mean detected|HVG/.test(n));
      const picker = methodPicker(reps, { supervised: true, initial });
      const fr = checkboxGroup([0.05, 0.1, 0.25, 0.5, 0.75, 1].map((f) => ({ value: f, label: `%${f * 100}` })), [0.1, 0.25, 0.5, 1]);
      const clfs = checkboxGroup([{ value: "LogReg", label: "LogReg" }, { value: "kNN-5", label: "kNN-5" }], ["LogReg", "kNN-5"]);
      const seeds = el("input", { type: "number", value: 3, min: 1, max: 10 });
      container.append(
        el("h4", { class: "mb" }, "Temsiller"), picker,
        el("h4", { class: "mb mt" }, "Eğitim verisi oranları"), fr,
        el("h4", { class: "mb mt" }, "Sınıflandırıcılar"), clfs,
        el("label", { class: "field mt" }, "Tekrar (tohum) sayısı", seeds));
      return {
        getParams() {
          const methods = picker.getSelected();
          if (!methods.length) throw new Error("En az bir temsil seçin");
          if (!fr.getSelected().length) throw new Error("En az bir oran seçin");
          if (!clfs.getSelected().length) throw new Error("Bir sınıflandırıcı seçin");
          return { methods, fractions: fr.getSelected(), classifiers: clfs.getSelected(), n_seeds: Number(seeds.value) };
        },
      };
    },
    renderResult(container, res) {
      const d = res.data;
      const methods = [...new Set(d.rows.map((r) => r.method))];
      let clf = d.classifiers.includes("LogReg") ? "LogReg" : d.classifiers[0];
      const pre = () => (clf === "LogReg" ? "logreg" : "knn5");
      const c = card("Eğitim verisi oranına göre Makro F1", `Her nokta ${d.seeds.length} tohumun ortalaması. Çizgi eğimi düşükse temsil az veriyle de iyi çalışıyor demektir.`);
      const host = el("div");
      const tableHost = el("div");
      if (d.classifiers.length > 1) c.querySelector(".card-head").append(seg(d.classifiers.map((x) => ({ value: x, label: x })), clf, (v) => { clf = v; draw(); }));
      c.append(host);
      container.append(c, card("Tablo", null, tableHost));
      const draw = () => {
        destroyIn(host); clear(host); clear(tableHost);
        const series = methods.map((m, i) => {
          const rs = d.fractions.map((f) => d.rows.find((r) => r.method === m && r.train_fraction === f));
          return {
            label: m, data: rs.map((r) => r?.[`${pre()}_macro_f1_mean`] ?? null), std: rs.map((r) => r?.[`${pre()}_macro_f1_std`] ?? null),
            color: seriesColor(i), dash: i >= 8 ? [6, 4] : [], pointStyle: ["circle", "rect", "triangle", "rectRot"][Math.floor(i / 8) % 4],
          };
        });
        lineChart(host, { labels: d.fractions.map((f) => `%${Math.round(f * 100)}`), series, title: `Makro F1 (${clf})`, xTitle: "Kullanılan eğitim verisi", height: "tall" });
        const rows = methods.map((m) => {
          const r = { method: m, kind: d.rows.find((x) => x.method === m).kind };
          for (const f of d.fractions) {
            const x = d.rows.find((y) => y.method === m && y.train_fraction === f);
            r[`f${f}`] = x?.[`${pre()}_macro_f1_mean`];
            r[`s${f}`] = x?.[`${pre()}_macro_f1_std`];
          }
          const lo = r[`f${d.fractions[0]}`], hi = r[`f${d.fractions[d.fractions.length - 1]}`];
          r.retained = hi ? lo / hi : null;
          return r;
        });
        tableHost.append(dataTable([
          { key: "method", label: "Yöntem" },
          { key: "kind", label: "Tür", render: (v) => kindBadge(v) },
          ...d.fractions.map((f) => ({ key: `f${f}`, label: `%${Math.round(f * 100)}`, num: true, heat: "col", best: "max", render: (v, r) => `${fmt.f4(v)} ± ${fmt.f4(r[`s${f}`])}` })),
          { key: "retained", label: "Korunan başarı", num: true, fmt: fmt.pct, title: "En düşük oran / en yüksek oran skoru" },
        ], rows, { sortKey: `f${d.fractions[0]}`, filename: `az_veri_${clf}.csv` }));
      };
      draw();
    },
  });
}

// =====================================================================
// Cross-condition generalisation
// =====================================================================
export function renderCondition(view) {
  analysisPage(view, {
    key: "cross_condition",
    title: "8. Koşul Geçişi (Biyolojik Durum Değişimi)",
    description: "Bir koşuldaki hücrelerle eğitip diğer koşuldaki hücrelerin tipini tahmin eder (ör. kontrol → IFN-β uyarılmış). Temsilin biyolojik durum değişimine karşı ne kadar sağlam olduğunu ölçer.",
    explain: el("div", {}, "Taban yöntemler (SVD/PCA/Autoencoder) yalnızca eğitim koşulundaki hücrelere uydurulur."),
    buildForm(container, m) {
      const counts = m.prep?.qc?.condition_counts;
      if (!counts) {
        container.append(notice("warn", "Bu veri setinde koşul sütunu seçilmedi. Veri Yükleme sekmesinde bir koşul sütunu seçip ön hazırlığı yeniden çalıştırın."));
        return { getParams() { throw new Error("Koşul sütunu yok"); } };
      }
      const conds = Object.keys(counts);
      let a = conds[0], b = conds[1] || conds[0];
      const reps = m.representations;
      const picker = methodPicker(reps, { supervised: true, initial: supervisedReps(reps).filter((n) => !/scBERT \(mean all\)|scBERT \(max\)/.test(n)) });
      const both = el("input", { type: "checkbox", checked: true });
      const opts = conds.map((c) => ({ value: c, label: `${c} (${counts[c]} hücre)` }));
      container.append(
        el("div", { class: "field-row" },
          el("label", { class: "field" }, "Eğitim koşulu", select(opts, a, (v) => { a = v; })),
          el("label", { class: "field" }, "Test koşulu", select(opts, b, (v) => { b = v; }))),
        el("label", { class: "check mb" }, both, "Ters yönü de çalıştır"),
        el("h4", { class: "mb mt" }, "Temsiller"), picker);
      return {
        getParams() {
          if (a === b) throw new Error("İki farklı koşul seçin");
          const methods = picker.getSelected();
          if (!methods.length) throw new Error("En az bir temsil seçin");
          return { methods, condition_a: a, condition_b: b, both_directions: both.checked };
        },
      };
    },
    renderResult(container, res) {
      const d = res.data;
      const methods = [...new Set(d.rows.map((r) => r.method))];
      let metric = "logreg_macro_f1";
      const c = card("Koşullar arası genelleme", "Her yön ayrı renk. Yüksek değer = temsil koşul değişiminden az etkileniyor.");
      const host = el("div");
      c.querySelector(".card-head").append(seg([
        { value: "logreg_macro_f1", label: "LogReg F1" }, { value: "knn5_macro_f1", label: "kNN-5 F1" },
        { value: "logreg_acc", label: "LogReg doğruluk" }, { value: "knn5_acc", label: "kNN-5 doğruluk" }], metric, (v) => { metric = v; draw(); }));
      c.append(host);
      const draw = () => {
        destroyIn(host); clear(host);
        const order = [...methods].sort((x, y) => avg(y) - avg(x));
        barChart(host, {
          labels: order,
          series: d.directions.map((dir) => ({ label: dir, data: order.map((m) => d.rows.find((r) => r.method === m && r.direction === dir)?.[metric]) })),
          horizontal: true, min: 0, max: 1, height: order.length > 6 ? "tall" : "",
        });
      };
      const avg = (m) => { const rs = d.rows.filter((r) => r.method === m); return rs.reduce((s, r) => s + r[metric], 0) / rs.length; };
      container.append(c);
      draw();
      container.append(card("Sonuç tablosu", null, dataTable([
        { key: "direction", label: "Yön" },
        { key: "method", label: "Yöntem" },
        { key: "kind", label: "Tür", render: (v) => kindBadge(v) },
        { key: "n_train", label: "Eğitim", num: true },
        { key: "n_test", label: "Test", num: true },
        { key: "logreg_macro_f1", label: "LogReg F1", num: true, fmt: fmt.f4, heat: "col", best: "max" },
        { key: "knn5_macro_f1", label: "kNN-5 F1", num: true, fmt: fmt.f4, heat: "col", best: "max" },
        { key: "logreg_acc", label: "LogReg doğr.", num: true, fmt: fmt.f4 },
        { key: "knn5_acc", label: "kNN-5 doğr.", num: true, fmt: fmt.f4 },
      ], d.rows, { sortKey: "logreg_macro_f1", filename: "kosul_gecisi.csv" })));
      for (const dir of d.directions) {
        const rs = d.rows.filter((r) => r.direction === dir);
        const classes = Object.keys(rs[0].per_class_logreg_f1);
        container.append(card(`Sınıf bazında LogReg F1 — ${dir}`, "Hangi hücre tipleri koşul değişiminden en çok etkileniyor?",
          matrixTable(rs.map((r) => r.method), classes, rs.map((r) => classes.map((c) => r.per_class_logreg_f1[c])), { corner: "yöntem \\ tip", fmt: fmt.f4, min: 0, max: 1 })));
      }
    },
  });
}

// =====================================================================
// Biological error analysis
// =====================================================================
export function renderBio(view) {
  analysisPage(view, {
    key: "bio_errors",
    title: "9. Biyolojik Hata Analizi",
    description: "Seçilen temsil + sınıflandırıcının en sık karıştırdığı hücre tipi çiftlerini bulur ve bu hücrelerde ayırt edici marker genlerin ifadesine bakar. Hatalar biyolojik geçiş bölgesinde mi yoksa rastgele mi?",
    explain: el("div", {}, "Her çift için üç grup karşılaştırılır: ", el("b", {}, "doğru sınıflanan gerçek tip"), ", ", el("b", {}, "yanlış sınıflanan hücreler"), " ve ", el("b", {}, "doğru sınıflanan tahmin edilen tip"),
      ". Yanlış sınıflananların ifadesi iki grubun arasında kalıyorsa hata biyolojik olarak anlamlıdır (ör. CD8 T → NK)."),
    buildForm(container, meta) {
      const reps = meta.representations;
      const sup = supervisedReps(reps);
      const picker = methodPicker(reps, { supervised: true, multi: false, initial: [sup.find((n) => /scFoundation/.test(n)) || sup[0]] });
      let clf = "LogReg";
      const pairs = el("input", { type: "number", value: 3, min: 1, max: 8 });
      const markers = el("input", { type: "number", value: 3, min: 1, max: 8 });
      container.append(el("h4", { class: "mb" }, "Temsil"), picker,
        el("label", { class: "field mt" }, "Sınıflandırıcı", select(state.system.classifiers.map((c) => ({ value: c, label: c })), clf, (v) => { clf = v; })),
        el("div", { class: "field-row mt" }, el("label", { class: "field" }, "İncelenecek çift sayısı", pairs), el("label", { class: "field" }, "Taraf başına marker gen", markers)));
      return {
        getParams() {
          const sel = picker.getSelected();
          if (!sel.length) throw new Error("Bir temsil seçin");
          return { method: sel[0], classifier: clf, n_pairs: Number(pairs.value), n_markers: Number(markers.value) };
        },
      };
    },
    renderResult(container, res) {
      const d = res.data;
      container.append(el("div", { class: "tiles" },
        tile("Temsil", d.method, d.classifier),
        tile("Makro F1", fmt.f4(d.metrics.macro_f1), `Doğruluk ${fmt.f4(d.metrics.accuracy)}`),
        tile("En sık karışma", d.top_confusions[0] ? `${d.top_confusions[0].true} → ${d.top_confusions[0].pred}` : "yok", d.top_confusions[0] ? `${d.top_confusions[0].count} hücre` : "")));
      const cm = d.confusion;
      const norm = cm.map((row) => { const s = row.reduce((a, b) => a + b, 0) || 1; return row.map((v) => v / s); });
      container.append(el("div", {},
        card("Karışıklık matrisi", "Satır = gerçek, sütun = tahmin; renk satır içi oran",
          matrixTable(d.classes, d.classes, norm, { corner: "gerçek \\ tahmin", min: 0, max: 1, diagonal: true, display: (i, j) => cm[i][j], fmt: (v) => fmt.int(v), title: (i, j) => `${d.classes[i]} → ${d.classes[j]}: ${cm[i][j]}` })),
        card("En sık karışan çiftler", null, dataTable([
          { key: "true", label: "Gerçek tip" }, { key: "pred", label: "Tahmin" }, { key: "count", label: "Hücre", num: true, heat: "col" },
        ], d.top_confusions, { sortKey: "count", filename: "karisan_ciftler.csv" }))));
      const groupColors = [seriesColor(0), seriesColor(1), seriesColor(2)];
      for (const p of d.focus_pairs) {
        const c = card(`${p.true} → ${p.pred} (${p.count} hücre)`, `Soldaki genler ${p.true} için, sağdakiler ${p.pred} için ayırt edicidir (log1p CP10K ortalama ifade).`);
        barChart(c, {
          labels: p.markers.map((m) => m.gene),
          series: [
            { label: `${p.true} (doğru)`, data: p.markers.map((m) => m.true_correct), color: groupColors[0] },
            { label: `${p.true} → ${p.pred} olarak yanlış`, data: p.markers.map((m) => m.misclassified), color: groupColors[1] },
            { label: `${p.pred} (doğru)`, data: p.markers.map((m) => m.pred_correct), color: groupColors[2] },
          ],
          title: "Ortalama ifade (log1p)", digits: 3,
        });
        const midCount = p.markers.filter((m) => m.misclassified != null && m.misclassified >= Math.min(m.true_correct, m.pred_correct) && m.misclassified <= Math.max(m.true_correct, m.pred_correct)).length;
        c.append(el("div", { class: "help mt" }, `${p.markers.length} marker genin ${midCount} tanesinde yanlış sınıflanan hücrelerin ifadesi iki doğru grubun arasında kalıyor`,
          midCount >= p.markers.length / 2 ? " → hatalar büyük ölçüde biyolojik geçiş sınırındaki hücrelerde." : "."));
        container.append(c);
      }
    },
  });
}
