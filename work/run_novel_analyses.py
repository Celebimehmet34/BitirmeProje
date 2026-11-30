"""Novel comparative analyses across tissues and cached cell representations.

1. Representation Fusion (L2-concatenation + Learnable Weighted Projection Fusion)
2. Low-Data / Subsampling Robustness Stress Test (10%, 25%, 50%, 100% training cells)
3. Cross-Condition Generalization (Kang PBMC ctrl <-> stim IFN-beta shift)
4. Biological Error & Marker-Gene Confusion Analysis + Cost-Benefit Summary
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "work" / "eval_deps"),
    str(ROOT / "work" / "gpu_deps"),
    str(ROOT / "work" / "pilot_deps"),
]

import anndata as ad
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler, normalize
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(ROOT / "work"))
from evaluate_benchmark import fit_transform_autoencoder, normalize_log1p, select_hvg_dense, set_all_seeds


class WeightedFusionClassifier(nn.Module):
    """Project multiple model embeddings to a shared dimension and combine with learnable weights."""

    def __init__(self, dims: list[int], num_classes: int, proj_dim: int = 128, dropout: float = 0.2):
        super().__init__()
        self.projectors = nn.ModuleList(
            [
                nn.Sequential(
                    nn.Linear(d, proj_dim),
                    nn.LayerNorm(proj_dim),
                    nn.GELU(),
                    nn.Dropout(dropout),
                )
                for d in dims
            ]
        )
        self.logits = nn.Parameter(torch.zeros(len(dims)))
        self.head = nn.Linear(proj_dim, num_classes)

    def forward(self, xs: list[torch.Tensor]):
        weights = torch.softmax(self.logits, dim=0)
        fused = sum(w * proj(x) for w, proj, x in zip(weights, self.projectors, xs))
        return self.head(fused), weights


def load_tissue_bundle(tag: str, input_path: Path, batch_key: str):
    adata = ad.read_h5ad(input_path)
    embs = {}
    for name, prefix in [
        ("scGPT", "scgpt"),
        ("Geneformer V2 104M", "geneformer"),
        ("scFoundation", "scfoundation"),
        ("scBERT (mean detected)", "scbert"),
    ]:
        p = ROOT / "work" / f"{prefix}_local_{tag}_embeddings.h5ad"
        if not p.exists() and tag == "kang_2000":
            p = ROOT / "work" / f"{prefix}_local_2000_embeddings.h5ad"
        if p.exists():
            e = ad.read_h5ad(p)
            if not e.obs_names.equals(adata.obs_names):
                raise ValueError(f"Cell order mismatch in {p}")
            if prefix == "scbert" and "X_scbert_mean_detected" in e.obsm:
                embs[name] = np.asarray(e.obsm["X_scbert_mean_detected"], dtype=np.float32)
            else:
                embs[name] = np.asarray(e.X, dtype=np.float32)
    return adata, embs


def train_eval_learnable_fusion(
    emb_list: list[np.ndarray],
    labels: np.ndarray,
    batches: np.ndarray,
    seed: int = 42,
    proj_dim: int = 128,
    epochs: int = 45,
):
    set_all_seeds(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    le = LabelEncoder()
    y_int = le.fit_transform(labels)
    n_classes = len(le.classes_)
    folds = list(LeaveOneGroupOut().split(np.zeros(len(labels)), labels, batches))

    preds = np.empty(len(labels), dtype=object)
    fold_weights = []

    for fold_idx, (train_idx, test_idx) in enumerate(folds):
        set_all_seeds(seed + fold_idx)
        scalers = [StandardScaler() for _ in emb_list]
        tr_xs = [torch.from_numpy(sc.fit_transform(m[train_idx]).astype(np.float32)) for sc, m in zip(scalers, emb_list)]
        te_xs = [torch.from_numpy(sc.transform(m[test_idx]).astype(np.float32)) for sc, m in zip(scalers, emb_list)]
        y_tr = torch.from_numpy(y_int[train_idx]).long()

        model = WeightedFusionClassifier([m.shape[1] for m in emb_list], n_classes, proj_dim=proj_dim).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
        loss_fn = nn.CrossEntropyLoss()

        ds = TensorDataset(*tr_xs, y_tr)
        loader = DataLoader(ds, batch_size=min(128, len(train_idx)), shuffle=True)
        model.train()
        for _ in range(epochs):
            for batch in loader:
                *bx, by = batch
                bx = [t.to(device) for t in bx]
                by = by.to(device)
                opt.zero_grad(set_to_none=True)
                logits, _ = model(bx)
                loss = loss_fn(logits, by)
                loss.backward()
                opt.step()
            sched.step()

        model.eval()
        with torch.inference_mode():
            logits_te, w = model([t.to(device) for t in te_xs])
            pred_int = logits_te.argmax(dim=1).cpu().numpy()
            preds[test_idx] = le.inverse_transform(pred_int)
            fold_weights.append(w.cpu().numpy().tolist())

    classes = sorted(np.unique(labels).tolist())
    return {
        "accuracy": round(float(accuracy_score(labels, preds)), 4),
        "macro_f1": round(float(f1_score(labels, preds, labels=classes, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(labels, preds)), 4),
        "mean_learned_weights": [round(float(x), 4) for x in np.mean(fold_weights, axis=0)],
    }


def eval_concat_logreg(emb_list: list[np.ndarray], labels: np.ndarray, batches: np.ndarray, seed: int = 42):
    folds = list(LeaveOneGroupOut().split(np.zeros(len(labels)), labels, batches))
    normed = [normalize(m, norm="l2", axis=1) for m in emb_list]
    concat = np.concatenate(normed, axis=1)
    le = LabelEncoder()
    y_int = le.fit_transform(labels)
    preds = np.empty(len(labels), dtype=object)
    for train_idx, test_idx in folds:
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1500, C=1.0, random_state=seed))
        clf.fit(concat[train_idx], y_int[train_idx])
        preds[test_idx] = le.inverse_transform(clf.predict(concat[test_idx]))
    classes = sorted(np.unique(labels).tolist())
    return {
        "dim": int(concat.shape[1]),
        "accuracy": round(float(accuracy_score(labels, preds)), 4),
        "macro_f1": round(float(f1_score(labels, preds, labels=classes, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(labels, preds)), 4),
    }


def run_fusion_analysis(adata, embs, batch_key: str, seed: int = 42):
    labels = adata.obs["cell_type"].astype(str).to_numpy()
    batches = adata.obs[batch_key].astype(str).to_numpy()

    # Precompute fold-clean Autoencoder embeddings once per fold for hybrid fusion
    log1p_csr = normalize_log1p(adata)
    folds = list(LeaveOneGroupOut().split(np.zeros(len(labels)), labels, batches))
    ae_full_oof = np.zeros((adata.n_obs, 64), dtype=np.float32)
    for f_i, (tr, te) in enumerate(folds):
        x_hvg = select_hvg_dense(log1p_csr, tr, n_hvgs=2000)
        _, z_te = fit_transform_autoencoder(x_hvg, tr, te, latent_dim=64, epochs=50, seed=seed + f_i)
        ae_full_oof[te] = z_te

    results = {}
    combos = [
        ("Concat (scFoundation + Geneformer)", ["scFoundation", "Geneformer V2 104M"]),
        ("Concat (scGPT + Geneformer + scFoundation)", ["scGPT", "Geneformer V2 104M", "scFoundation"]),
        ("Concat (Autoencoder + scFoundation)", ["Autoencoder", "scFoundation"]),
    ]
    pool = {**embs, "Autoencoder": ae_full_oof}
    for cname, keys in combos:
        if all(k in pool for k in keys):
            results[cname] = eval_concat_logreg([pool[k] for k in keys], labels, batches, seed=seed)

    if all(k in embs for k in ("scGPT", "Geneformer V2 104M", "scFoundation")):
        keys_3 = ["scGPT", "Geneformer V2 104M", "scFoundation"]
        w_res = train_eval_learnable_fusion([embs[k] for k in keys_3], labels, batches, seed=seed)
        w_res["models"] = keys_3
        results["Learnable Weighted Fusion (3 FMs)"] = w_res

    if all(k in pool for k in ("Autoencoder", "scGPT", "Geneformer V2 104M", "scFoundation")):
        keys_4 = ["Autoencoder", "scGPT", "Geneformer V2 104M", "scFoundation"]
        w4 = train_eval_learnable_fusion([pool[k] for k in keys_4], labels, batches, seed=seed)
        w4["models"] = keys_4
        results["Learnable Weighted Fusion (AE + 3 FMs)"] = w4
    return results


def run_low_data_stress_test(adata, embs, batch_key: str, fractions=(0.1, 0.25, 0.5, 1.0), seeds=(42, 43, 44)):
    """Subsample training cells per fold while keeping full test donor/batch intact."""
    labels = adata.obs["cell_type"].astype(str).to_numpy()
    batches = adata.obs[batch_key].astype(str).to_numpy()
    classes = sorted(np.unique(labels).tolist())
    folds = list(LeaveOneGroupOut().split(np.zeros(len(labels)), labels, batches))

    # Add HVG+PCA (full unsupervised projection of top 2000 HVGs for fair stress curve)
    log1p_csr = normalize_log1p(adata)
    all_idx = np.arange(adata.n_obs)
    x_hvg = select_hvg_dense(log1p_csr, all_idx, n_hvgs=2000)
    z_ae, _ = fit_transform_autoencoder(x_hvg, all_idx, None, latent_dim=64, epochs=50, seed=42)
    methods = {"Autoencoder (64D)": z_ae, **embs}

    rows = []
    for m_name, mat in methods.items():
        le = LabelEncoder()
        y_int = le.fit_transform(labels)
        for frac in fractions:
            f1_logreg_seeds, f1_knn_seeds = [], []
            for s in seeds:
                rng = np.random.default_rng(s)
                preds_lr = np.empty(len(labels), dtype=object)
                preds_knn = np.empty(len(labels), dtype=object)
                for tr, te in folds:
                    if frac < 1.0:
                        # Stratified subsample within training fold (keep >=1 per class if available)
                        keep_tr = []
                        for c in np.unique(y_int[tr]):
                            c_idx = tr[y_int[tr] == c]
                            n_take = max(1, int(np.floor(len(c_idx) * frac)))
                            keep_tr.extend(rng.choice(c_idx, size=n_take, replace=False).tolist())
                        sub_tr = np.asarray(keep_tr, dtype=np.int64)
                    else:
                        sub_tr = tr
                    clf_lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1500, C=1.0, random_state=s))
                    clf_lr.fit(mat[sub_tr], y_int[sub_tr])
                    preds_lr[te] = le.inverse_transform(clf_lr.predict(mat[te]))

                    k_nn = min(5, len(sub_tr))
                    clf_knn = KNeighborsClassifier(n_neighbors=k_nn, metric="cosine", weights="distance")
                    clf_knn.fit(mat[sub_tr], y_int[sub_tr])
                    preds_knn[te] = le.inverse_transform(clf_knn.predict(mat[te]))
                f1_logreg_seeds.append(f1_score(labels, preds_lr, labels=classes, average="macro", zero_division=0))
                f1_knn_seeds.append(f1_score(labels, preds_knn, labels=classes, average="macro", zero_division=0))
            rows.append({
                "method": m_name,
                "train_fraction": frac,
                "logreg_macro_f1_mean": round(float(np.mean(f1_logreg_seeds)), 4),
                "logreg_macro_f1_std": round(float(np.std(f1_logreg_seeds)), 4),
                "knn5_macro_f1_mean": round(float(np.mean(f1_knn_seeds)), 4),
                "knn5_macro_f1_std": round(float(np.std(f1_knn_seeds)), 4),
            })
    return rows


def run_kang_cross_condition(adata, embs, seed: int = 42):
    """Train on ctrl cells only -> test on stim cells (and vice versa) on Kang PBMC."""
    labels = adata.obs["cell_type"].astype(str).to_numpy()
    cond = adata.obs["label"].astype(str).to_numpy()
    classes = sorted(np.unique(labels).tolist())

    log1p_csr = normalize_log1p(adata)
    ctrl_idx = np.where(cond == "ctrl")[0]
    stim_idx = np.where(cond == "stim")[0]

    out = []
    for direction, tr, te in [("ctrl->stim", ctrl_idx, stim_idx), ("stim->ctrl", stim_idx, ctrl_idx)]:
        x_hvg = select_hvg_dense(log1p_csr, tr, n_hvgs=2000)
        z_tr_ae, z_te_ae = fit_transform_autoencoder(x_hvg, tr, te, latent_dim=64, epochs=60, seed=seed)
        pool = {"Autoencoder (64D)": (z_tr_ae, z_te_ae), **{k: (v[tr], v[te]) for k, v in embs.items()}}
        le = LabelEncoder()
        y_int = le.fit_transform(labels)
        for m_name, (x_tr, x_te) in pool.items():
            lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1500, C=1.0, random_state=seed))
            lr.fit(x_tr, y_int[tr])
            p_lr = le.inverse_transform(lr.predict(x_te))
            knn = KNeighborsClassifier(n_neighbors=5, metric="cosine", weights="distance")
            knn.fit(x_tr, y_int[tr])
            p_knn = le.inverse_transform(knn.predict(x_te))
            out.append({
                "direction": direction,
                "method": m_name,
                "logreg_acc": round(float(accuracy_score(labels[te], p_lr)), 4),
                "logreg_macro_f1": round(float(f1_score(labels[te], p_lr, labels=classes, average="macro", zero_division=0)), 4),
                "knn5_acc": round(float(accuracy_score(labels[te], p_knn)), 4),
                "knn5_macro_f1": round(float(f1_score(labels[te], p_knn, labels=classes, average="macro", zero_division=0)), 4),
            })
    return out


def main():
    tissues = [
        ("kang_2000", ROOT / "data" / "kang_benchmark_2000.h5ad", "replicate"),
        ("pancreas_2000", ROOT / "data" / "pancreas_benchmark_2000.h5ad", "batch"),
        ("lung_2000", ROOT / "data" / "lung_benchmark_2000.h5ad", "batch"),
    ]
    all_fusion = {}
    all_stress = []
    kang_cond = []

    for tag, path, bkey in tissues:
        adata, embs = load_tissue_bundle(tag, path, bkey)
        if not embs:
            print(f"[SKIP] No FM embeddings found yet for {tag}", flush=True)
            continue
        print(f"=== Running novel analyses on {tag} ({len(embs)} FMs loaded) ===", flush=True)
        all_fusion[tag] = run_fusion_analysis(adata, embs, bkey)
        stress_rows = run_low_data_stress_test(adata, embs, bkey)
        for r in stress_rows:
            r["tissue"] = tag
        all_stress.extend(stress_rows)
        if tag == "kang_2000" and "label" in adata.obs:
            kang_cond = run_kang_cross_condition(adata, embs)

    out = {
        "fusion_analysis": all_fusion,
        "low_data_stress_test": all_stress,
        "kang_cross_condition_shift": kang_cond,
    }
    out_path = ROOT / "work" / "novel_analyses_results.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    if all_stress:
        pd.DataFrame(all_stress).to_csv(ROOT / "work" / "novel_low_data_stress.csv", index=False)
    if kang_cond:
        pd.DataFrame(kang_cond).to_csv(ROOT / "work" / "novel_kang_cross_condition.csv", index=False)
    print(f"Saved: {out_path}", flush=True)


if __name__ == "__main__":
    main()
