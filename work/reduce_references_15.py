from pathlib import Path
import re
import shutil

root = Path(r"C:\BitProRap")
incoming = Path(r"C:\Users\mehme\.codex\attachments\b415b1f4-76ee-4178-94a3-3af98c393f0a\Yapıştırılan metin.txt")
friend = incoming.read_text(encoding="utf-8-sig")
text = friend


def replace_once(old, new):
    global text
    assert text.count(old) == 1, old[:100]
    text = text.replace(old, new, 1)


replace_once(
    "This project will use the 104-million-parameter V2 model, which is more practical for the available hardware; the 316-million-parameter model may be evaluated if resources permit.",
    "The 104-million-parameter V2 model is planned as the initial checkpoint; its suitability for the available hardware will be verified in pilot runs. The 316-million-parameter model may be evaluated if resources permit.",
)
replace_once(r"\cite{scfoundationCode}", r"\cite{hao2024}")

old = next(p for p in text.splitlines() if p.startswith("Wu et al. benchmarked"))
replace_once(old, r"Wu et al. benchmarked six foundation models on two gene-level and four cell-level tasks and found that no single model consistently performed best \cite{wu2025}. This finding supports task-specific evaluation rather than assuming that one model will be suitable for every setting.")

old = next(p for p in text.splitlines() if p.startswith("Liu et al. evaluated"))
replace_once(old, r"Table~\ref{tab:benchmarks} summarises three independent evaluations that motivate the use of common data splits, strong baselines, and clearly defined task settings. Their results provide context for comparing individual models; they do not establish that combining model representations will improve performance.")

lines = text.splitlines(keepends=True)
text = "".join(line for line in lines if not (
    line.startswith("Liu et al.\\ (scEval)")
    or line.startswith("Ahlmann-Eltze et al. \\cite")
    or line.startswith("BioLLM \\cite")
))

old = next(p for p in text.splitlines() if p.startswith("Full fine-tuning updates"))
replace_once(old, r"Full fine-tuning updates all model weights. Parameter-efficient adaptation can instead retain the pretrained weights and train a small set of additional parameters. He et al. introduced scPEFT, which integrates learnable adapters into single-cell foundation models. In the evaluated disease-specific and cross-species settings, the study reported improved predictive performance and lower GPU memory use than conventional fine-tuning \cite{he2026scpeft}. This provides a methodological basis for considering parameter-efficient adaptation when full fine-tuning exceeds the available resources. Feasibility and performance for the datasets selected in this project will require separate evaluation.")

old = next(p for p in text.splitlines() if p.startswith("Differences in pretraining objectives"))
replace_once(old, r"Differences in pretraining objectives motivate the investigation of whether multiple representations contain complementary information. However, differences in model rankings across tasks do not prove complementarity or guarantee that fusion will improve performance. Related work also explores information beyond expression profiles. GenePT constructs cell representations from language-model embeddings of gene descriptions and reports competitive results on gene-property and cell type classification tasks \cite{chen2025genept}. The scGenePT preprint combines gene-level language embeddings with scGPT for perturbation prediction \cite{istrate2024scgenept}. These approaches motivate the integration of different information sources, although their settings differ from the proposed fusion of cell representations from four expression-based models. In biomedical imaging, BioFuse combines embeddings from multiple foundation models through concatenation and searches for suitable model combinations \cite{hossain2026}. It provides a methodological reference for representation fusion; its imaging results cannot be assumed to transfer directly to scRNA-seq classification.")

old = next(p for p in text.splitlines() if p.startswith("BioLLM is a standardised"))
replace_once(old, r"BioLLM is a standardised framework that provides a common interface to scBERT, Geneformer, scGPT, and scFoundation for cell representation extraction, annotation, and related tasks \cite{biollmDocs}. Because it covers the same four models, it is closely related to the comparative component of this project. The planned implementation will use each model's official code directly, so that preprocessing and checkpoint choices remain under the control of the project. Running several models side by side is therefore not presented as the main research contribution.")

old = next(p for p in text.splitlines() if p.startswith("The intended contribution is"))
replace_once(old, "The intended contribution is to evaluate the learnable weighted fusion of four representations obtained from the same cells under a common protocol, alongside individual models, feasible fine-tuning experiments, and simple fusion baselines. The selected literature provides methodological context rather than an exhaustive basis for claiming that this is the first such study. Learned fusion weights will be examined together with ablation experiments to assess model contributions; the weights alone will not be interpreted as a definitive measure of importance or evidence of biological causality.")

replace_once(
    r"\cite{scbertCode,scgptCode,scfoundationCode,geneformerDocs}",
    r"\cite{yang2022,cui2024,hao2024,geneformerHF}",
)
text = text.replace("he2025scpeft", "he2026scpeft")

bib_path = root / "kaynaklar.bib"
bib_before = bib_path.read_text(encoding="utf-8-sig")
entries = {}
for part in re.split(r"(?=^@)", bib_before, flags=re.MULTILINE):
    if not part.strip():
        continue
    match = re.match(r"@\w+\{([^,]+),", part)
    assert match, part[:100]
    entries[match.group(1)] = part.strip()

entries["geneformerHF"] = r"""@misc{geneformerHF,
  author = {{Theodoris Lab}},
  title = {{Geneformer}: official model card and pretrained checkpoints},
  year = {{n.d.}},
  howpublished = {\url{https://huggingface.co/ctheodoris/Geneformer}},
  note = {Accessed: 1 November 2026}
}"""
entries["he2026scpeft"] = r"""@article{he2026scpeft,
  author = {He, Fei and Fei, Ruixin and Krull, Jordan E. and others},
  title = {Harnessing the power of single-cell large language models with parameter-efficient fine-tuning using {scPEFT}},
  journal = {Nature Machine Intelligence},
  year = {2026},
  volume = {8},
  pages = {118--133},
  doi = {10.1038/s42256-025-01170-z}
}"""
entries["chen2025genept"] = r"""@article{chen2025genept,
  author = {Chen, Yiqun and Zou, James},
  title = {Simple and effective embedding model for single-cell biology built from {ChatGPT}},
  journal = {Nature Biomedical Engineering},
  year = {2025},
  volume = {9},
  pages = {483--493},
  doi = {10.1038/s41551-024-01284-6}
}"""
entries["istrate2024scgenept"] = r"""@article{istrate2024scgenept,
  author = {Istrate, Ana-Maria and Li, Donghui and Karaletsos, Theofanis},
  title = {{scGenePT}: Is language all you need for modeling single-cell perturbations?},
  journal = {bioRxiv},
  year = {2024},
  doi = {10.1101/2024.10.23.619972},
  note = {Preprint}
}"""

citations = list(dict.fromkeys(
    key.strip()
    for group in re.findall(r"\\cite\w*\*?(?:\[[^\]]*\])*\{([^}]+)\}", text)
    for key in group.split(",")
))
assert len(citations) == 15, citations
assert set(citations) <= set(entries), set(citations) - set(entries)
new_bib = "\n\n".join(entries[key] for key in citations) + "\n"

# Keep the supplied template settings, section order, and inactive future sections.
assert text.split(r"\section{Introduction}")[0] == friend.split(r"\section{Introduction}")[0]
assert re.findall(r"\\(?:sub)*section\*?\{[^}]+\}", text) == re.findall(r"\\(?:sub)*section\*?\{[^}]+\}", friend)
tail_start = "%   BÖLÜM-3: SİSTEM TASARIMI"
assert text.split(tail_start)[1] == friend.split(tail_start)[1]
assert text.count(r"\iffalse") == friend.count(r"\iffalse")
assert len(re.findall(r"^@\w+\{", new_bib, re.MULTILINE)) == 15

backup = root / "work" / "backups" / "references-15-2026-11-01"
assert not backup.exists(), f"Backup already exists: {backup}"
backup.mkdir(parents=True)
shutil.copy2(root / "arge.tex", backup / "arge.before-reference-reduction.tex")
shutil.copy2(bib_path, backup / "kaynaklar.before-reference-reduction.bib")
shutil.copy2(incoming, backup / "friend-latest-original.tex")
(root / "arge.tex").write_text(text, encoding="utf-8", newline="\r\n")
bib_path.write_text(new_bib, encoding="utf-8", newline="\r\n")
print(f"Saved arge.tex and kaynaklar.bib with {len(citations)} cited references.")
print("Template settings, section order, and disabled sections preserved.")
print("Cited keys:", ", ".join(citations))
print("Backup:", backup)
