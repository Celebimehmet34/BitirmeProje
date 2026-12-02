"""Shared paths and constants for the web interface backend."""

import sys
from pathlib import Path

WEBAPP = Path(__file__).resolve().parents[1]
ROOT = WEBAPP.parent  # BitirmeProje/
WORK = ROOT / "work"
DATA = ROOT / "data"
STORAGE = WEBAPP / "storage"
DATASETS_DIR = STORAGE / "datasets"
STATIC_DIR = WEBAPP / "static"
HGNC_PATH = DATA / "hgnc_complete_set.txt"

DATASETS_DIR.mkdir(parents=True, exist_ok=True)

# Re-use the project's own analysis code (evaluate_benchmark.py, run_novel_analyses.py ...).
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

# Representation names produced by the project's evaluation code. Supervised
# evaluation re-fits these baselines inside every fold (no leakage), exactly as
# evaluate_benchmark.py does.
SVD_NAME = "Log1p + SVD (50D)"
PCA_NAME = "HVG + PCA (50D)"
HARMONY_NAME = "Harmony (HVG+PCA)"


def ae_name(dim: int) -> str:
    return f"Autoencoder ({dim}D)"


CLASSIFIERS = ["kNN-5", "LogReg", "SVM-RBF", "MLP"]

# Foundation models: script, output prefix, display name, and the asset files
# the project's runner scripts expect (see work/run_*_local.py).
FOUNDATION_MODELS = {
    "scgpt": {
        "display": "scGPT",
        "script": "run_scgpt_local.py",
        "prefix": "scgpt",
        "dim": 512,
        "needs_cuda": False,
        "assets": [
            "scGPT_human/args.json",
            "scGPT_human/vocab.json",
            "scGPT_human/best_model.pt",
            "scGPT_source/scgpt",
        ],
        "input": "Gen sembolleri; sıfır olmayan genler ~50 düzeye ayrılır (binning), en fazla 1.200 token.",
        "pooling": "<cls> vektörü (512D)",
    },
    "geneformer": {
        "display": "Geneformer V2 104M",
        "script": "run_geneformer_local.py",
        "prefix": "geneformer",
        "dim": 768,
        "needs_cuda": True,
        "needs_ensembl": True,
        "assets": [
            "geneformer_v2_104m/geneformer/token_dictionary_gc104M.pkl",
            "geneformer_v2_104m/geneformer/gene_median_dictionary_gc104M.pkl",
            "geneformer_v2_104m/geneformer/ensembl_mapping_dict_gc104M.pkl",
            "geneformer_v2_104m/Geneformer-V2-104M",
        ],
        "input": "Ensembl kimlikleri; medyan-normalize ifadeye göre sıralanmış gen tokenları (rank).",
        "pooling": "<cls> vektörü (768D)",
    },
    "scfoundation": {
        "display": "scFoundation",
        "script": "run_scfoundation_local.py",
        "prefix": "scfoundation",
        "dim": 3072,
        "needs_cuda": True,
        "assets": [
            "scFoundation_source/model/models/models.ckpt",
            "scFoundation_source/model/OS_scRNA_gene_index.19264.tsv",
        ],
        "gene_list": ("scFoundation_source/model/OS_scRNA_gene_index.19264.tsv", "gene_name"),
        "input": "19.264 genlik sabit listeye hizalama, log1p(CP10K), t4 + log toplam sayım tokenı.",
        "pooling": "2 özet token + max + ortalama (3.072D)",
    },
    "scbert": {
        "display": "scBERT",
        "script": "run_scbert_local.py",
        "prefix": "scbert",
        "dim": 200,
        "needs_cuda": True,
        "assets": [
            "scBERT_assets/panglao_pretrain.pth",
            "scBERT_assets/gene2vec_16906.npy",
            "scBERT_assets/Neurips_scbert_300.h5ad",
            "scBERT_source",
        ],
        "input": "16.906 genlik sabit panel, log2(1+CP10K), 5'te kesme, tam sayı düzeyleri.",
        "pooling": "Gen vektörlerinin ortalaması / tespit edilen genlerin ortalaması / max (200D)",
    },
}

# Embeddings the project already produced for its three benchmark tissues.
BUILTIN_DATASETS = {
    "kang": {
        "name": "PBMC (Kang 2018) – 2.000 hücre",
        "file": DATA / "kang_benchmark_2000.h5ad",
        "label_key": "cell_type",
        "batch_key": "replicate",
        "condition_key": "label",
        "embedding_tag": "2000",
        "description": "8 donör, 7 hücre tipi, IFN-β uyarımı (ctrl/stim) koşulu.",
    },
    "pancreas": {
        "name": "Pankreas (scIB) – 2.000 hücre",
        "file": DATA / "pancreas_benchmark_2000.h5ad",
        "label_key": "cell_type",
        "batch_key": "batch",
        "condition_key": None,
        "embedding_tag": "pancreas_2000",
        "description": "9 dizileme teknolojisi (güçlü batch etkisi), 10 hücre tipi.",
    },
    "lung": {
        "name": "Akciğer (CELLxGENE) – 2.000 hücre",
        "file": DATA / "lung_benchmark_2000.h5ad",
        "label_key": "cell_type",
        "batch_key": "batch",
        "condition_key": "smoking",
        "embedding_tag": "lung_2000",
        "description": "12 donör, 9 hücre tipi (nadir sınıflar içerir).",
    },
}
