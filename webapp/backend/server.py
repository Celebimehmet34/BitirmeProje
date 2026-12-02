"""FastAPI server for the single-cell representation comparison interface."""

import importlib.util
import shutil
import tempfile
from pathlib import Path

from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import analyses as an
from . import datasets as dsm
from . import models as fmm
from . import pipeline
from .config import BUILTIN_DATASETS, CLASSIFIERS, FOUNDATION_MODELS, STATIC_DIR, STORAGE
from .jobs import manager

app = FastAPI(title="Tek Hücre Temsil Karşılaştırma Arayüzü")


def _err(exc: Exception, code: int = 400):
    raise HTTPException(status_code=code, detail=str(exc))


def _meta_or_404(ds_id: str) -> dict:
    try:
        return dsm.load_meta(ds_id)
    except (FileNotFoundError, ValueError) as exc:
        _err(exc, 404)


# ---------------------------------------------------------------- system

@app.get("/api/system")
def system():
    pkgs = {}
    for p in ("anndata", "sklearn", "scipy", "torch", "harmonypy", "transformers", "umap"):
        pkgs[p] = importlib.util.find_spec(p) is not None
    return {
        "cuda": fmm.cuda_info(),
        "packages": pkgs,
        "models": fmm.all_availability(),
        "classifiers": CLASSIFIERS,
        "builtin": {
            k: {"name": v["name"], "description": v["description"], "available": v["file"].exists(),
                "dataset_id": f"builtin_{k}", "registered": (dsm.DATASETS_DIR / f"builtin_{k}" / "meta.json").exists()}
            for k, v in BUILTIN_DATASETS.items()
        },
    }


# ---------------------------------------------------------------- datasets

@app.get("/api/datasets")
def list_datasets():
    return dsm.list_datasets()


@app.post("/api/datasets/upload")
async def upload(file: UploadFile = File(...), name: str = Form("")):
    if not file.filename.lower().endswith(".h5ad"):
        _err(ValueError("Lütfen AnnData .h5ad dosyası yükleyin"))
    tmp_dir = STORAGE / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=tmp_dir, suffix=".h5ad") as tmp:
        while chunk := await file.read(8 * 1024 * 1024):
            tmp.write(chunk)
        tmp_path = Path(tmp.name)
    try:
        meta = dsm.create_from_upload(name or Path(file.filename).stem, tmp_path)
    except Exception as exc:  # noqa: BLE001
        tmp_path.unlink(missing_ok=True)
        _err(exc)
    return meta


@app.post("/api/datasets/builtin/{key}")
def add_builtin(key: str):
    if key not in BUILTIN_DATASETS:
        _err(KeyError(key), 404)
    try:
        return dsm.create_builtin(key)
    except Exception as exc:  # noqa: BLE001
        _err(exc)


@app.get("/api/datasets/{ds_id}")
def get_dataset(ds_id: str):
    meta = _meta_or_404(ds_id)
    meta["active_jobs"] = [j.to_dict() for j in manager.list(ds_id, active_only=True)]
    return meta


@app.delete("/api/datasets/{ds_id}")
def delete_dataset(ds_id: str):
    _meta_or_404(ds_id)
    if manager.list(ds_id, active_only=True):
        _err(ValueError("Bu veri setinde çalışan bir iş var"))
    an.invalidate(ds_id)
    dsm.delete_dataset(ds_id)
    return {"ok": True}


@app.post("/api/datasets/{ds_id}/prepare")
def prepare(ds_id: str, config: dict = Body(...)):
    meta = _meta_or_404(ds_id)
    if any(j.kind == "prepare" for j in manager.list(ds_id, active_only=True)):
        _err(ValueError("Ön hazırlık zaten çalışıyor"))
    an.invalidate(ds_id)
    job = manager.submit("prepare", f"Ön hazırlık: {meta['name']}", lambda ctx: pipeline.prepare_dataset(ds_id, config, ctx), ds_id)
    dsm.update_meta(ds_id, lambda m: m.__setitem__("status", "queued"))
    return job.to_dict()


@app.post("/api/datasets/{ds_id}/models/{key}/run")
def run_model(ds_id: str, key: str):
    _meta_or_404(ds_id)
    if key not in FOUNDATION_MODELS:
        _err(KeyError(key), 404)
    job = manager.submit("model", f"{FOUNDATION_MODELS[key]['display']} embedding", lambda ctx: pipeline.run_single_model(ds_id, key, ctx), ds_id)
    return job.to_dict()


@app.post("/api/datasets/{ds_id}/embeddings")
async def upload_embedding(ds_id: str, file: UploadFile = File(...), name: str = Form(...), model: str = Form(""), obsm_key: str = Form("")):
    meta = _meta_or_404(ds_id)
    if meta.get("status") != "ready":
        _err(ValueError("Önce ön hazırlığı tamamlayın"))
    name = name.strip()
    if not name:
        _err(ValueError("Temsil adı gerekli"))
    suffix = Path(file.filename).suffix.lower()
    tmp_dir = STORAGE / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=tmp_dir, suffix=suffix) as tmp:
        while chunk := await file.read(8 * 1024 * 1024):
            tmp.write(chunk)
        tmp_path = Path(tmp.name)
    try:
        import anndata as ad
        import pandas as pd

        prepared = ad.read_h5ad(dsm.dataset_dir(ds_id) / "prepared.h5ad", backed="r")
        cell_ids = pd.Index(prepared.obs_names.astype(str))
        prepared.file.close()
        if model in FOUNDATION_MODELS and suffix == ".h5ad" and not obsm_key:
            # Known model + .h5ad: register under the model's standard name(s), as the project does.
            names = fmm.register_fm_output(ds_id, model, tmp_path, cell_ids, f"Yüklenen dosya: {file.filename}")
            dsm.update_meta(ds_id, lambda m: m["fm_status"].setdefault(model, {}).update({"status": "done", "detail": f"Yüklenen dosyadan: {file.filename}"}))
        else:
            mats = dsm.read_embedding_file(tmp_path, cell_ids, obsm_key or None)
            kind = "foundation" if model in FOUNDATION_MODELS else "user"
            names = []
            for suffix_key, mat in mats.items():
                nm = name if not suffix_key else f"{name} ({suffix_key.replace('X_', '')})"
                dsm.register_representation(ds_id, nm, mat, kind, f"Yüklenen dosya: {file.filename}", {"model": model or None})
                names.append(nm)
            if model in FOUNDATION_MODELS:
                dsm.update_meta(ds_id, lambda m: m["fm_status"].setdefault(model, {}).update({"status": "done", "detail": f"Yüklenen dosyadan: {file.filename}"}))
    except Exception as exc:  # noqa: BLE001
        _err(exc)
    finally:
        tmp_path.unlink(missing_ok=True)
    an.invalidate(ds_id)
    return {"registered": names}


@app.delete("/api/datasets/{ds_id}/representations")
def delete_rep(ds_id: str, name: str):
    _meta_or_404(ds_id)
    dsm.remove_representation(ds_id, name)
    return {"ok": True}


@app.get("/api/datasets/{ds_id}/download/{what}")
def download(ds_id: str, what: str):
    _meta_or_404(ds_id)
    files = {"prepared": ("prepared.h5ad", "application/octet-stream"), "manifest": ("manifest.csv", "text/csv")}
    if what not in files:
        _err(KeyError(what), 404)
    p = dsm.dataset_dir(ds_id) / files[what][0]
    if not p.exists():
        _err(FileNotFoundError(p.name), 404)
    return FileResponse(p, media_type=files[what][1], filename=f"{ds_id}_{files[what][0]}")


# ---------------------------------------------------------------- analyses

@app.post("/api/datasets/{ds_id}/analyses/{kind}")
def start_analysis(ds_id: str, kind: str, params: dict = Body(...)):
    meta = _meta_or_404(ds_id)
    if kind not in an.ANALYSES:
        _err(KeyError(kind), 404)
    if meta.get("status") != "ready":
        _err(ValueError("Veri seti hazır değil; önce ön hazırlığı tamamlayın"))
    title, fn = an.ANALYSES[kind]
    job = manager.submit(kind, f"{title}: {meta['name']}", lambda ctx: fn(ds_id, params, ctx), ds_id)
    return job.to_dict()


@app.get("/api/datasets/{ds_id}/results")
def list_results(ds_id: str, analysis: str | None = None):
    meta = _meta_or_404(ds_id)
    res = meta.get("results", [])
    if analysis:
        res = [r for r in res if r["analysis"] == analysis]
    return sorted(res, key=lambda r: r["created"], reverse=True)


@app.get("/api/datasets/{ds_id}/results/{rid}")
def get_result(ds_id: str, rid: str):
    _meta_or_404(ds_id)
    try:
        return dsm.load_result(ds_id, rid)
    except (FileNotFoundError, ValueError) as exc:
        _err(exc, 404)


@app.delete("/api/datasets/{ds_id}/results/{rid}")
def delete_result(ds_id: str, rid: str):
    _meta_or_404(ds_id)
    dsm.delete_result(ds_id, rid)
    return {"ok": True}


# ---------------------------------------------------------------- jobs

@app.get("/api/jobs")
def list_jobs(dataset_id: str | None = None):
    return [j.to_dict() for j in manager.list(dataset_id)[:50]]


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, log_from: int = 0):
    job = manager.get(job_id)
    if not job:
        _err(KeyError(job_id), 404)
    return job.to_dict(log_from)


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    return {"ok": manager.cancel(job_id)}


@app.exception_handler(Exception)
async def unhandled(_request, exc):
    return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")


def _cleanup_tmp():
    shutil.rmtree(STORAGE / "tmp", ignore_errors=True)


_cleanup_tmp()
