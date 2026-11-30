"""Donor-held-out 5-NN comparison on one shared Kang cell sample."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "work" / "gpu_deps"), str(ROOT / "work" / "pilot_deps")]

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics import accuracy_score, f1_score, balanced_accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.neighbors import KNeighborsClassifier


def score(matrix, labels, groups, folds, *, baseline=False):
    predictions = np.empty(labels.shape, dtype=object)
    for train, test in folds:
        if baseline:
            # Fit the count baseline only on the training donors in each fold.
            reducer = TruncatedSVD(n_components=50, random_state=42)
            train_x = reducer.fit_transform(matrix[train])
            test_x = reducer.transform(matrix[test])
        else:
            train_x, test_x = matrix[train], matrix[test]
        classifier = KNeighborsClassifier(n_neighbors=5, metric="cosine", weights="distance")
        classifier.fit(train_x, labels[train])
        predictions[test] = classifier.predict(test_x)
    classes = sorted(np.unique(labels).tolist())
    precision, recall, class_f1, support = precision_recall_fscore_support(
        labels, predictions, labels=classes, zero_division=0
    )
    return {
        "accuracy": round(float(accuracy_score(labels, predictions)), 4),
        "macro_f1": round(float(f1_score(labels, predictions, labels=classes, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(labels, predictions)), 4),
        "per_class": {
            label: {
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "f1": round(float(f), 4),
                "support": int(n),
            }
            for label, p, r, f, n in zip(classes, precision, recall, class_f1, support)
        },
        "predictions": predictions,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(ROOT / "data" / "kang_pilot_500.h5ad"))
    parser.add_argument("--tag", default="pilot_500")
    args = parser.parse_args()
    pilot = ad.read_h5ad(args.input)
    labels = pilot.obs["cell_type"].astype(str).to_numpy()
    groups = pilot.obs["replicate"].astype(str).to_numpy()
    folds = list(LeaveOneGroupOut().split(np.zeros(len(labels)), labels, groups))
    if len(folds) != 8:
        raise ValueError("Expected eight donor-held-out folds")
    counts = pilot.X.tocsr().astype(np.float32) if sparse.issparse(pilot.X) else sparse.csr_matrix(pilot.X)
    totals = np.asarray(counts.sum(axis=1)).ravel()
    normalized = counts.multiply(10000 / totals[:, None]).tocsr()
    normalized.data = np.log1p(normalized.data)

    matrices = {"log1p counts + 50 SVD components": normalized}
    names = {
        "scGPT": f"scgpt_local_{pilot.n_obs}_embeddings.h5ad",
        "Geneformer V2 104M": f"geneformer_local_{pilot.n_obs}_embeddings.h5ad",
        "scFoundation": f"scfoundation_local_{pilot.n_obs}_embeddings.h5ad",
        "scBERT": f"scbert_local_{pilot.n_obs}_embeddings.h5ad",
    }
    for name, file in names.items():
        embedded = ad.read_h5ad(ROOT / "work" / file)
        if not embedded.obs_names.equals(pilot.obs_names) or not np.isfinite(embedded.X).all():
            raise ValueError(f"Invalid cell order or nonfinite values: {name}")
        matrices[name] = np.asarray(embedded.X, dtype=np.float32)
        if name == "scBERT":
            for key, display_name in (
                ("X_scbert_mean_detected", "scBERT mean over detected genes"),
                ("X_scbert_max", "scBERT max over all genes"),
            ):
                if key in embedded.obsm:
                    matrix = np.asarray(embedded.obsm[key], dtype=np.float32)
                    if matrix.shape[0] != pilot.n_obs or not np.isfinite(matrix).all():
                        raise ValueError(f"Invalid cell order or nonfinite values: {display_name}")
                    matrices[display_name] = matrix
    results = {}
    prediction_frame = pd.DataFrame(
        {"cell_id": pilot.obs_names, "donor": groups, "true_cell_type": labels}
    )
    for name, matrix in matrices.items():
        result = score(matrix, labels, groups, folds, baseline=name.startswith("log1p"))
        prediction_frame[name] = result.pop("predictions")
        results[name] = result
    report = {
        "dataset": f"Kang 2018, same {pilot.n_obs} cells and labels for all methods",
        "input": args.input,
        "folds": "leave-one-donor-out (8 donors)",
        "classifier": "5-nearest-neighbor, cosine distance, distance-weighted vote",
        "baseline": "log1p of counts normalized to 10000; 50 SVD components fitted only on training donors",
        "classes": pilot.obs["cell_type"].value_counts().to_dict(),
        "metrics": results,
        "limits": [
            "Exploratory benchmark; final claims require review of pretraining data overlap.",
            "Geneformer mapping covers 89.6% of the raw counts in the 500-cell validation sample.",
            "scBERT mean pooling is an explicit shared-probe representation choice; its upstream workflow uses a fine-tuned classifier head.",
            "scGPT was run on CPU; model times across devices are not directly comparable.",
            "Overlap between the Kang cells and each model's pretraining data has not been audited.",
        ],
    }
    out = ROOT / "work" / f"{args.tag}_donor_holdout_results.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    prediction_frame.to_csv(ROOT / "work" / f"{args.tag}_donor_holdout_predictions.csv", index=False)
    print(json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
