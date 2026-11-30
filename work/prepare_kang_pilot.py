"""Prepare a reproducible 500-cell technical pilot from the Kang 2018 PBMC data."""

from pathlib import Path
import hashlib
import json

import anndata as ad
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCE = DATA / "kang_2018.h5ad"
HGNC = DATA / "hgnc_complete_set.txt"
OUTPUT = DATA / "kang_pilot_500.h5ad"
MANIFEST = DATA / "kang_pilot_500_manifest.csv"
SUMMARY = DATA / "kang_pilot_500_summary.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


adata = ad.read_h5ad(SOURCE)
if adata.shape != (24673, 15706):
    raise ValueError(f"Unexpected Kang data shape: {adata.shape}")
for key in ("cell_type", "replicate"):
    if key not in adata.obs:
        raise ValueError(f"Missing metadata: {key}")
if not adata.obs_names.is_unique or not adata.var_names.is_unique:
    raise ValueError("Cell or gene names are not unique")
values = adata.X.data if hasattr(adata.X, "data") else np.asarray(adata.X).ravel()
if np.min(values) < 0 or not np.all(values == np.floor(values)):
    raise ValueError("The input matrix does not contain nonnegative integer counts")

# Exact approved-symbol matches only. Ambiguous aliases are deliberately excluded.
hgnc = pd.read_csv(
    HGNC, sep="\t", usecols=["symbol", "ensembl_gene_id"], dtype=str
).dropna()
mapping = hgnc.drop_duplicates("symbol").set_index("symbol")["ensembl_gene_id"]
adata.var["ensembl_id"] = pd.Index(adata.var_names).map(mapping).to_numpy()
adata.obs["n_counts"] = np.asarray(adata.X.sum(axis=1)).ravel().astype("int64")

# The pilot checks model setup; its small class counts are not a final benchmark.
eligible = adata.obs["cell_type"] != "Megakaryocytes"
chosen = adata.obs.loc[eligible].sample(n=500, random_state=42).index
pilot = adata[chosen, :].copy()
pilot.write_h5ad(OUTPUT, compression="gzip")

pilot.obs[["cell_type", "replicate", "label", "n_counts"]].rename(
    columns={"replicate": "donor", "label": "condition"}
).to_csv(MANIFEST, index_label="cell_id")

gene_match = adata.var["ensembl_id"].notna().to_numpy()
gene_counts = np.asarray(adata.X.sum(axis=0)).ravel()
summary = {
    "source": "Kang et al. 2018, pertpy processed AnnData, Figshare file 34464122",
    "source_url": "https://ndownloader.figshare.com/files/34464122",
    "source_sha256": sha256(SOURCE),
    "hgnc_url": "https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt",
    "hgnc_sha256": sha256(HGNC),
    "selection": "Exclude Megakaryocytes; pandas sample(n=500, random_state=42)",
    "source_shape": list(adata.shape),
    "pilot_shape": list(pilot.shape),
    "donor_counts": pilot.obs["replicate"].value_counts().to_dict(),
    "cell_type_counts": pilot.obs["cell_type"].value_counts().to_dict(),
    "exact_ensembl_matches": int(gene_match.sum()),
    "total_genes": int(adata.n_vars),
    "mapped_count_fraction": float(gene_counts[gene_match].sum() / gene_counts.sum()),
    "note": "HGNC mapping is provisional for Geneformer; confirm vocabulary compatibility before model extraction.",
}
SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(summary, indent=2, ensure_ascii=False))
