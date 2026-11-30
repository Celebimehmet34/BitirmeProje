from pathlib import Path
import re
import shutil

ROOT = Path(r'C:\BitProRap')
tex_path = ROOT / 'arge.tex'
bib_path = ROOT / 'kaynaklar.bib'
original_tex = tex_path.read_text(encoding='utf-8-sig')
original_bib = bib_path.read_text(encoding='utf-8-sig')
text = original_tex

def replace_once(old, new):
    global text
    if text.count(old) != 1:
        raise ValueError(f'Expected one occurrence: {old[:100]}')
    text = text.replace(old, new, 1)

def body(label, following, replacement):
    global text
    anchor = '\\label{' + label + '}\n'
    start = text.index(anchor) + len(anchor)
    end = text.index(following, start)
    text = text[:start] + replacement.strip() + '\n\n' + text[end:]

scope = r'''
Single-cell RNA sequencing (scRNA-seq) enables gene expression to be examined at the level of individual cells. The high dimensionality and sparsity of these data make the extraction of representations that preserve biological information an important analytical challenge. Tools such as Scanpy provide an established framework for quality control, normalisation, dimensionality reduction, and cell type annotation \cite{wolf2018}.

The objective of this graduation project is to compare the cellular feature representations obtained from scGPT, Geneformer, scBERT, and scFoundation under a common evaluation protocol. In accordance with the project proposal, the study will examine representation extraction from pretrained models, task-specific adaptation of selected models, and the fusion of representations using learnable weights. A \emph{foundation model} is a model pretrained on a large dataset whose learned representations can be transferred to different tasks. An \emph{embedding} is a numerical vector that represents a cell. The four models differ in their pretraining objectives and input representations and should therefore not be treated as instances of an identical generative architecture \cite{yang2022,theodoris2023,cui2024,hao2024}.

Cell type classification is planned as the primary downstream task. The study will address the following research questions:
\begin{enumerate}[leftmargin=*,itemsep=4pt]
  \item How do the models differ in classification performance when representations of the same cells are extracted with frozen model weights and evaluated using a common classifier?
  \item To what extent does fine-tuning selected models improve performance relative to the use of frozen representations, subject to the available computational resources?
  \item Does fusion with learnable weights improve performance over the strongest individual model and simple representation fusion baselines?
\end{enumerate}

The scope includes the assessment of publicly accessible human scRNA-seq datasets with cell type labels, model-specific preprocessing, cell representation extraction, and comparative experiments. Pancreatic and peripheral blood mononuclear cell (PBMC) datasets are candidate data sources. For example, the scFoundation study provides access information for the Baron, Segerstolpe, and Zheng68K datasets \cite{hao2024}. The final dataset versions, cell counts, and annotation granularity will be determined after the availability of raw counts, sample metadata, and suitable usage conditions has been assessed. This report does not claim that dataset acquisition or experimental evaluation has been completed.

The foundation models will not be pretrained from scratch. New wet-laboratory experiments, clinical deployment, and an extensive perturbation prediction benchmark are outside the mandatory scope. Clustering and visualisations of batch effects may be considered as supporting analyses if time permits. The expected outputs include reproducible experiment files, comparisons of individual models and fusion methods, an assessment of feasible fine-tuning settings, performance tables, and computational cost records. Any improvement from fusion is a hypothesis to be tested rather than an assumed outcome.

Interim Report 1 presents the aim and scope, a literature review supported by references, system requirements, and a feasibility assessment. Detailed system design and experimental results will be presented in subsequent reports.
'''

literature = r'''
\paragraph{Single-cell foundation models.}
Yang et al. introduced scBERT, which follows a BERT-style approach combining pretraining on unlabelled scRNA-seq data with supervised fine-tuning for cell type annotation. The model aims to learn relationships between genes and transfer this information to annotation tasks \cite{yang2022}. It will therefore provide a comparison point for both pretrained representation extraction and task-specific adaptation.

Geneformer was introduced as a context-aware, attention-based model pretrained on approximately 30 million single-cell transcriptomes \cite{theodoris2023}. It encodes genes in a ranked sequence after scaling their expression values using gene-level statistics from the pretraining corpus. The official tokenizer requires raw counts and Ensembl gene identifiers and specifies input without feature selection \cite{geneformerDocs}. Consequently, supplying an identical normalised matrix restricted to the same genes to every model would not, by itself, establish a fair comparison.

Cui et al. developed scGPT using a generative pretraining approach on more than 33 million cells. The model uses gene identities and expression information and has been evaluated on tasks including cell type annotation, batch integration, and perturbation response prediction \cite{cui2024}. This project will focus on cell-level representations and classification rather than reproducing every task investigated in the original study.

Hao et al. introduced scFoundation, a model with 100 million parameters and an asymmetric transformer-like architecture, pretrained on more than 50 million human single-cell profiles. The study examined tasks including gene expression enhancement, cell type annotation, and drug response prediction \cite{hao2024}. Representation extraction must preserve the gene ordering and expression transformations specified by the official implementation \cite{scfoundationCode}.

\begin{table}[htbp]
\centering
\caption{Key differences between the models relevant to the proposed comparison}
\label{tab:modeller}
\small
\begin{tabularx}{\linewidth}{@{}p{2.15cm}XX@{}}
\toprule
\textbf{Model} & \textbf{Main approach} & \textbf{Considerations for this project} \\
\midrule
scBERT & Pretraining followed by fine-tuning for annotation & Gene ordering, expression encoding, and cell representation extraction \\
Geneformer & Rank-based encoding of genes & Raw counts, Ensembl mapping, and a tokenizer consistent with the selected version \\
scGPT & Generative pretraining using gene and expression information & Gene vocabulary, expression transformations, and representation extraction settings \\
scFoundation & Asymmetric architecture with broad gene coverage & Official gene index, input preparation, and memory requirements \\
\bottomrule
\end{tabularx}
\end{table}

Given the differences in Table~\ref{tab:modeller}, the common basis of the comparison will be the use of the same cells and evaluation splits. Model versions, pretrained weight files, gene vocabularies, representation dimensions, and pooling methods will be recorded separately. Since representation dimensions depend on the model and checkpoint, a single fixed dimension will not be assumed for all models.

\paragraph{Independent benchmarks and baseline methods.}
Kedzierska et al. evaluated scGPT and Geneformer representations obtained without additional task-specific training on five datasets. They found that highly variable gene (HVG) selection, Harmony, and scVI could perform better in certain settings involving the preservation of cell type structure and batch integration \cite{kedzierska2025}. These findings concern the evaluated model versions and zero-shot conditions; they do not establish that all foundation models are ineffective across all tasks. For this project, the implication is that large-scale pretraining alone is insufficient evidence of superiority and that simple baselines should be included.

Boiarsky et al. re-evaluated scBERT and reported that logistic regression could match or outperform it in cell type annotation on two datasets \cite{boiarsky2024}. A baseline based on HVG selection, principal component analysis (PCA), and logistic regression is therefore planned. The evaluation will assess the value of the learned representations beyond the ranking of deep learning models alone.

Wu et al. benchmarked six foundation models on two gene-level and four cell-level tasks and found that no single model consistently performed best \cite{wu2025}. Ahlmann-Eltze et al. found that the models evaluated for expression prediction after single and double gene perturbations did not outperform simple baselines \cite{ahlmann2025}. Although perturbation prediction differs from the primary classification task of this project, the latter study reinforces the need for strong baselines and task-specific evaluation.

\paragraph{Representation fusion and existing software frameworks.}
Differences in pretraining objectives motivate the investigation of whether multiple representations contain complementary information. However, differences in model rankings across tasks do not prove that their representations are complementary or that fusion will improve performance. In biomedical imaging, BioFuse combines embeddings from multiple foundation models through concatenation and searches for suitable model combinations \cite{hossain2026}. It provides a methodological reference for representation fusion; its imaging results cannot be assumed to transfer directly to scRNA-seq classification.

BioLLM provides a common framework for cell representation extraction, annotation, and the use of different single-cell models \cite{biollmDocs}. Helical provides access to pretrained biological models and fine-tuning workflows \cite{helicalCode}. These frameworks are potential infrastructure components for this project. Running four models through a common interface is therefore not presented as the main research contribution.

The intended contribution is to evaluate the learnable weighted fusion of four representations obtained from the same cells under a common protocol, alongside individual models, feasible fine-tuning experiments, and simple fusion baselines. The literature review does not establish the absence of related approaches across the entire field; accordingly, no absolute claim of being the first such study is made. Learned fusion weights will be examined as supporting indicators of model behaviour and will not be interpreted as evidence of biological causality.
'''

system_analysis = r'''
The proposed system is a research workflow that accepts labelled scRNA-seq data and produces model-specific cell representations and comparative evaluation outputs. Its primary users are the project team. A web interface or a continuously deployed service is not a mandatory deliverable.

\paragraph{Inputs and outputs.}
The inputs are a cell-by-gene raw count matrix, gene identifiers, cell type labels, and, where available, donor, sample, study, or batch metadata. Pretrained model weights, gene vocabularies, and experiment configurations are additional inputs. Dataset sources, versions, access locations, and usage conditions will be recorded. Stable cell identifiers will be used to align outputs from different models.

The outputs will include cell representation matrices, training/validation/test split files, classifier and fusion weights, cell type predictions, confusion matrices, performance tables, and resource usage records. Each stored representation will remain traceable to the dataset and model configuration used to generate it.

\paragraph{Functional requirements.}
\begin{enumerate}[leftmargin=*,itemsep=4pt]
  \item Data acquisition and quality control will identify missing or duplicate gene identifiers, invalid counts, label distributions, and cell-level measurement characteristics. Filtering thresholds will be determined after dataset inspection rather than treated as universally valid biological criteria.
  \item A common raw dataset will be retained, and preprocessing will follow the requirements of each model's official implementation. Vocabulary match rates, unmatched genes, and applied transformations will be documented.
  \item Representations from the four models will be aligned using the same cell identifiers. If a model cannot process some cells, the main comparison will use the intersection of cells supported by all models, and exclusions will be reported.
  \item Frozen representations will be evaluated using a common classifier family and comparable hyperparameter search budgets. HVG/PCA with logistic regression will serve as a baseline using the same data splits.
  \item The scope of fine-tuning will be determined by pilot measurements of memory use and execution time. Experiments that update foundation model weights will be reported separately from experiments that train only a classifier.
  \item Representation fusion will investigate projection into a common dimension followed by combination with learnable weights. Its contribution will be assessed against equal weighting with the same projection structure, direct concatenation, and the strongest individual model.
\end{enumerate}

\paragraph{Evaluation and prevention of data leakage.}
Training a classifier on labelled data using the outputs of a frozen foundation model will be referred to as \emph{probing}. This setting will be distinguished from zero-shot use without task-specific training. Full fine-tuning also updates the foundation model weights, whereas the initial fusion experiments will retain frozen foundation models.

Training, validation, and test splits will be shared across all comparison settings. Where the metadata permit, group-based splitting will prevent cells from the same donor or sample from appearing in different splits. If group information is unavailable, stratified splitting by cell type will be used and the limitation will be stated. The suitability of evaluating classes with very few observations will also be assessed. PCA, data-dependent feature selection and scaling, projections, and classifiers will be fitted using training data only. Hyperparameters will be selected using validation data. Per-cell transformations and fixed gene statistics inherited from pretraining will be specified separately.

Test data will not be used to select models or fusion weights. Potential overlap between evaluation and pretraining data will be investigated using published dataset lists where possible. If overlap cannot be established, the evaluation data will not be described as definitively unseen. Independent benchmarks also identify pretraining overlap as a limitation when interpreting results \cite{kedzierska2025}.

Macro-F1, which gives equal weight to each class, will be the primary performance metric. Accuracy, class-specific precision and recall, and confusion matrices will provide supporting information. This choice is intended to prevent poor performance on rare cell types from being obscured by overall accuracy. Subject to resource availability, experiments will be repeated with three random seeds and reported using the mean and standard deviation. Any reduction in the number of repetitions will be documented. No unsupported percentage improvement will be specified in advance; observed differences relative to the strongest individual model and baseline methods will be reported.

\paragraph{Non-functional requirements and constraints.}
Package versions, random seeds, pretrained weight identifiers, data splits, and experiment configurations will be stored to support reproducibility. Representation extraction time and classifier/fusion training time will be recorded separately. Peak GPU memory use and total execution time will be measured where possible. Short training times on cached representations will not be presented as eliminating the cost of foundation model inference. Principal constraints include the free Colab quota, session interruptions, incompatible gene vocabularies, annotation consistency, and potential overlap with pretraining data.
'''

feasibility = r'''
Feasibility is assessed by considering the available software infrastructure, the constraints of free Colab resources, and the report submission schedule. The following assessment distinguishes documented capabilities from conditions that require pilot measurements.
'''

software = r'''
The software workflow will use Python and Google Colab notebooks. Scanpy and AnnData support data loading, storage of cell and gene annotations, and preprocessing \cite{wolf2018}. NumPy and SciPy will support numerical operations, while pandas will be used for tabular data management. Scikit-learn is planned for baseline classifiers and evaluation metrics, and PyTorch for learnable fusion. Figures will be generated using Matplotlib or Seaborn. Exact package versions will be established through installation tests.

Official code and pretrained weights associated with the original publications will be prioritised for model inference \cite{scbertCode,scgptCode,scfoundationCode,geneformerDocs}. BioLLM will be assessed as an alternative means of accessing the four models through a common framework, but its use will not be assumed to guarantee methodological equivalence \cite{biollmDocs}. Any differences introduced by a wrapper, including preprocessing or checkpoint changes, will be documented.

The models may require different versions of PyTorch, CUDA, and additional packages. Compatibility within a single Colab environment will therefore not be assumed. Separate installation notebooks and pinned dependency lists are planned for each model, with representations exchanged in a common file format. Model-independent checks will verify gene identifier mapping and cell ordering. In particular, the Geneformer requirement for raw counts without prior feature selection will be preserved \cite{geneformerDocs}.

Software feasibility will be established by completing the workflow from installation to representation storage for each model on a small shared subset of cells. Checks will examine the number of output rows, cell ordering, representation dimensions, and the presence of finite numerical values. Code versions and experiment configurations will be tracked using Git. Usage conditions for software packages and model weights will be checked separately; open-source code will not be taken to imply identical licences for all associated data and weights. Available code and pretrained weights provide a starting point, but successful installation of all models in Colab has not yet been demonstrated.
'''

hardware = r'''
The project is planned to use Google Colab's free tier. According to Google's official documentation, free resources are not guaranteed, and GPU types, usage limits, and session durations may vary \cite{colabFAQ}. The plan therefore does not assume a particular GPU model, a fixed amount of GPU memory, or uninterrupted execution. The experimental budget will be determined from the CPU/RAM/GPU resources allocated during pilot sessions and from measured execution times and memory use.

\begin{table}[htbp]
\centering
\caption{Hardware and resource usage plan under free Colab constraints}
\label{tab:donanim}
\small
\begin{tabularx}{\linewidth}{@{}p{3.1cm}XX@{}}
\toprule
\textbf{Workload} & \textbf{Planned execution} & \textbf{Constraint and mitigation} \\
\midrule
Data preparation and baselines & CPU processing while preserving sparse matrices & Avoid unnecessary conversion to dense matrices; process data in chunks \\
Representation extraction & One model at a time on a GPU, if allocated & Start with small mini-batches and save completed chunks \\
Fusion and classification & Training on stored cell representations & Train small modules without repeatedly loading foundation models \\
Selected-model fine-tuning & GPU execution if pilot measurements permit & Limit hyperparameter trials; consider partial or parameter-efficient adaptation if supported \\
Persistent storage & Save intermediate outputs and checkpoints to team storage & Do not retain the only copy on the temporary session disk \\
\bottomrule
\end{tabularx}
\end{table}

The foundation models will be executed sequentially rather than loaded into GPU memory simultaneously. Extracted cell representations will be stored and reused for classification and fusion experiments, reducing the need to repeat foundation model inference during training. Unnecessary gene-level intermediate tensors will not be retained; storage will focus on cell-level outputs.

The storage budget will be calculated once dataset sizes and representation dimensions have been established. For $N$ cells and a representation dimension of $d_m$ for model $m$, float32 cell representations alone require approximately $4N\sum_{m=1}^{4}d_m$ bytes. This estimate excludes raw data, model weights, temporary tensors, and training checkpoints. Model parameter counts or representation file sizes alone will therefore not be treated as evidence of sufficient GPU memory for training.

The execution priorities are to validate the four models on a small subset, extract frozen representations, conduct baseline and fusion comparisons, and subsequently fine-tune selected models. If fine-tuning exceeds the available quota, an approach that updates fewer parameters may be assessed for a model that supports it. Such an experiment will be distinguished from full fine-tuning. Persistent resource limitations and any experiments that cannot be completed will be reported. Pretraining the foundation models from scratch is outside this budget. Hardware feasibility remains conditional on pilot measurements; completion of full fine-tuning for all four models within the free quota is not guaranteed.
'''

time = r'''
The project started on 9 October 2026. Interim Report 1 is due on 6 November, and Interim Report 2 is due on 4 December. The final report deadline is provisionally set to 31 December 2026. The schedule therefore covers 12 weeks. The bars in Figure~\ref{fig:gantt} indicate planned work periods and do not constitute a record of completed experiments.

\begin{figure}[htbp]
\centering
\begingroup
\setlength{\tabcolsep}{2pt}
\renewcommand{\arraystretch}{1.35}
\newcommand{\gbar}{\rule{0.8\linewidth}{1.05ex}}
\footnotesize
\begin{tabularx}{\linewidth}{@{}p{5.3cm}*{12}{>{\centering\arraybackslash}X}@{}}
\toprule
\textbf{Work package} & \textbf{1} & \textbf{2} & \textbf{3} & \textbf{4} & \textbf{5} & \textbf{6} & \textbf{7} & \textbf{8} & \textbf{9} & \textbf{10} & \textbf{11} & \textbf{12} \\
\midrule
Literature, aim, and scope & \gbar & \gbar & \gbar & \gbar & & & & & & & & \\
System analysis and feasibility & & \gbar & \gbar & \gbar & & & & & & & & \\
Interim Report 1 preparation & & & \gbar & \gbar & \gbar & & & & & & & \\
Data selection, splits, and setup & & & \gbar & \gbar & \gbar & & & & & & & \\
Pilot and representation extraction & & & & & \gbar & \gbar & \gbar & & & & & \\
Baseline and individual-model tests & & & & & & \gbar & \gbar & \gbar & & & & \\
Fusion development and experiments & & & & & & & \gbar & \gbar & \gbar & \gbar & & \\
Selected-model fine-tuning & & & & & & & & \gbar & \gbar & \gbar & & \\
Interim Report 2 preparation & & & & & & & & \gbar & \gbar & & & \\
Repetitions and contribution analysis & & & & & & & & & & \gbar & \gbar & \\
Final report and final checks & & & & & & & & & & & \gbar & \gbar \\
\midrule
\textbf{Report submission} & & & & & $\diamond$ & & & & $\diamond$ & & & $\diamond$ \\
\bottomrule
\end{tabularx}
\endgroup
\caption{Gantt schedule for 9 October--31 December 2026. Bars indicate planned work periods; diamonds indicate report submissions.}
\label{fig:gantt}
\end{figure}

\begin{table}[htbp]
\centering
\caption{Week ranges and submission dates in the Gantt schedule}
\label{tab:haftalar}
\small
\begin{tabularx}{\linewidth}{@{}cXcX@{}}
\toprule
\textbf{Week} & \textbf{Date range (2026)} & \textbf{Week} & \textbf{Date range (2026)} \\
\midrule
1 & 9--15 October & 7 & 20--26 November \\
2 & 16--22 October & 8 & 27 November--3 December \\
3 & 23--29 October & 9 & 4--10 December \\
4 & 30 October--5 November & 10 & 11--17 December \\
5 & 6--12 November & 11 & 18--24 December \\
6 & 13--19 November & 12 & 25--31 December \\
\bottomrule
\end{tabularx}
\vspace{6pt}
\parbox{\linewidth}{\footnotesize Submissions: Interim Report 1 -- 6 November (start of Week 5); Interim Report 2 -- 4 December (start of Week 9); Final Report -- 31 December (end of Week 12; provisional).}
\end{table}

The first submission will establish the scope, literature review, requirements, and feasibility assessment with supporting references. For the second submission, the objective is to document data preparation, the representation extraction workflow, the system design, and the initial comparisons available at that stage. Fusion comparisons, feasible fine-tuning experiments, repeated runs, and cost analysis are planned before the final submission. These are intended outputs rather than claims of performance that has already been measured.

Representation extraction depends on data preparation and installation, while fusion requires aligned outputs for a common set of cells. To mitigate Colab interruptions, work will be divided into smaller units and intermediate outputs will be saved. The final two weeks are reserved for analysis and reporting. The two students will share model setup and literature review tasks and evaluate the results jointly. If delays occur, mandatory comparisons will be prioritised by reducing optional tasks and hyperparameter searches.
'''

body('subsec:amac_kapsam', '\\subsection{Literatür Analizi / Literature Review}', scope)
body('subsec:literatur', '\n% =====================================================================\n%   BÖLÜM-2:', literature)
body('subsec:sistem_analizi', '\\subsection{Fizibilite / Feasibility}', system_analysis)
body('subsec:fizibilite', '\\subsubsection{Yazılım Fizibilitesi / Software Feasibility}', feasibility)
body('subsubsec:yazilim_fizibilitesi', '\\subsubsection{Donanım Fizibilitesi / Hardware Feasibility}', software)
body('subsubsec:donanim_fizibilitesi', '\\subsubsection{Zaman Fizibilitesi (Gantt) / Time Feasibility (Gantt)}', hardware)
body('subsubsec:zaman_fizibilitesi', '\n% =====================================================================\n%   BÖLÜM-3:', time)

replace_once(r'\def\DILBAYRAGI{1}', r'\def\DILBAYRAGI{0}')
text = text.replace('SST öneri formundaki BLM9000 dersi; Türkçe dil seçimi korunur.',
                    'BLM9000 is retained as specified in the project proposal; the report language is English.')
replace_once(r'\selectlanguage{turkish}' + '\n' + r'\tableofcontents',
             r'\selectlanguage{english}' + '\n' + r'\tableofcontents')

full_title = 'Comparative Analysis of Generative Models for Single-Cell Gene Expression Data'
replace_once('Tek Hücre Gen İfadesi Verileri Üzerinde Üretken Modellerin Karşılaştırma Analizi', full_title)
replace_once(r'Tek Hücre Gen İfadesi\\[4pt] Verileri Üzerinde\\[4pt] Üretken Modellerin\\[4pt] Karşılaştırma Analizi',
             r'Comparative Analysis\\[4pt] of Generative Models\\[4pt] for Single-Cell\\[4pt] Gene Expression Data')
text = text.replace('Ara Rapor 1}', 'Interim Report 1}')
text = text.replace('Arş. Gör. Dr. Sultan Sevgi TURGUT ÖGME',
                    'Research Asst. Dr. Sultan Sevgi TURGUT ÖGME')

headings = {
    'Giriş / Introduction': 'Introduction',
    'Amaç ve Kapsam / Aim and Scope': 'Aim and Scope',
    'Literatür Analizi / Literature Review': 'Literature Review',
    'Sistem Analizi ve Fizibilite / System Analysis and Feasibility': 'System Analysis and Feasibility',
    'Sistem Analizi / System Analysis': 'System Analysis',
    'Fizibilite / Feasibility': 'Feasibility',
    'Yazılım Fizibilitesi / Software Feasibility': 'Software Feasibility',
    'Donanım Fizibilitesi / Hardware Feasibility': 'Hardware Feasibility',
    'Zaman Fizibilitesi (Gantt) / Time Feasibility (Gantt)': 'Time Feasibility (Gantt)',
    'Sistem Tasarımı / System Design': 'System Design',
    'Sistemin Genel Görünümü ve Önerilen Metot / Overview of the System and Proposed Method': 'Overview of the System and Proposed Method',
    'Materyal ve Veri Kümesi / Material and Dataset': 'Material and Dataset',
    'Kullanılan Yöntemler / Methods Used': 'Methods Used',
    'Deneysel Sonuçlar / Experimental Results': 'Experimental Results',
    'Performans Analizi / Performance Analysis': 'Performance Analysis',
    'Karşılaştırmalı Analiz / Comparative Analysis': 'Comparative Analysis',
    'Sonuç ve Tartışma / Conclusion and Discussion': 'Conclusion and Discussion',
    'Ekler/ Appendices': 'Appendices',
}
for old, new in headings.items():
    replace_once('{' + old + '}', '{' + new + '}')
text = text.replace(r'\markboth{Giriş}{}', r'\markboth{Introduction}{}')
text = text.replace(r'\markboth{Sistem Analizi ve Fizibilite}{}', r'\markboth{System Analysis and Feasibility}{}')
replace_once(r'\renewcommand{\bibname}{References / Kaynakça}',
             r'\renewcommand{\bibname}{References}' + '\n' + r'\renewcommand{\refname}{References}')

# Preserve the disabled blocks and their positions; translate their instructions.
disabled_text = {
    r'\section*{Özet}': r'\section*{Summary}',
    r'\addcontentsline{toc}{section}{Özet}': r'\addcontentsline{toc}{section}{Summary}',
    'Bu bölüme projenin amacını, kullanılan yöntemi ve elde edilen temel sonuçları özetleyen 150--250 kelimelik Türkçe metni yazınız. Yapılan çalışmanın katkısı somut veriler ve mümkünse sayısal başarım ölçütleri ile ifade edilmelidir. Bu bölüm final veya bütünleme öncesi yazılmalıdır, ara raporlarda yazılmayacaktır.':
        'Write a 150--250-word summary of the project objective, methodology, and principal findings. Describe the contribution using concrete evidence and quantitative performance measures where available. Complete this section for the final report; it is excluded from interim reports.',
    r'\textbf{Anahtar Kelimeler:} Anahtar kelime 1, Anahtar kelime 2, Anahtar kelime 3':
        r'\textbf{Keywords:} Keyword 1, Keyword 2, Keyword 3',
    'In this section, write a 150–250-word text in Turkish summarizing the project’s objective, the method used, and the key findings. The contribution of the study should be expressed using concrete data and, if possible, quantitative performance metrics. This section must be written before the final or make-up exam; it should not be included in interim reports.':
        'Write a 150--250-word abstract in English summarising the project objective, methodology, and principal findings. Support the contribution with concrete evidence and quantitative performance measures where available. Complete this section for the final report; it is excluded from interim reports.',
    'Sistemin önerilen metodolojisi ve verinin sistem içindeki akışını gösteren blok diyagramlar bu bölümde açıklanır.':
        'Describe the proposed methodology and provide block diagrams illustrating the flow of data through the system.',
    'Kullanılan veri kümesinin kaynağı, boyutu, öznitelikleri ve ön işleme adımları burada açıklanır.':
        'Describe the dataset source, size, features, and preprocessing steps.',
    'Projede kullanılan yapay zekâ modelleri, algoritmalar ve matematiksel modeller detaylı olarak anlatılır.':
        'Explain the artificial intelligence models, algorithms, and mathematical formulations used in the project.',
    'Gerçekleştirilen deneyler, kullanılan değerlendirme ölçütleri (doğruluk, F1 skoru vb.) ve elde edilen sonuçlar yorumlanır.':
        'Present the experiments, evaluation metrics, and results, and discuss their implications.',
    'Elde edilen sonuçlar literatürdeki diğer çalışmalar veya temel (baseline) modeller ile karşılaştırılır.':
        'Compare the results with relevant studies and baseline methods.',
    'Bu bölümde projenin genel bir değerlendirmesi yapılır, sağlanan katkılar, karşılaşılan kısıtlar ve gelecekte yapılabilecek çalışmalar özetlenir.':
        'Evaluate the project as a whole and summarise its contributions, limitations, and directions for future work.',
    'Çalışmanın GitHub Reposu, Video Linki/QR Kodu : GitHub Repository, Video Link/QR Code':
        'Project GitHub repository and video link/QR code.',
}
for old, new in disabled_text.items():
    replace_once(old, new)

bib = original_bib.replace('year = {{t.y.}}', 'year = {{n.d.}}')
bib = bib.replace(r'Eri{\c s}im: 30 Ekim 2026', 'Accessed: 30 October 2026')
bib = bib.replace(r'{scBERT} resm{\^i} kod deposu', '{scBERT} official code repository')
bib = bib.replace(r'{scGPT} resm{\^i} kod deposu', '{scGPT} official code repository')

# Structural and reference checks, without rendering or inspecting page layout.
labels = lambda s: re.findall(r'\\label\{([^}]+)\}', s)
cites = lambda s: [tuple(k.strip() for k in group.split(',')) for group in re.findall(r'\\cite\{([^}]+)\}', s)]
assert labels(text) == labels(original_tex), 'Label ordering changed.'
assert cites(text) == cites(original_tex), 'Citation ordering changed.'
for pattern in [r'\\documentclass[^\n]+', r'\\usepackage\[[^\n]+\]\{geometry\}', r'\\titlespacing[^\n]+']:
    assert re.findall(pattern, text) == re.findall(pattern, original_tex), 'Formatting settings changed.'
uncommented = '\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('%'))
active = re.sub(r'\\iffalse\b.*?\\fi\b', '', uncommented, flags=re.S)
assert re.findall(r'\\section\{([^}]+)\}', active) == ['Introduction', 'System Analysis and Feasibility']
keys = {key.strip() for group in re.findall(r'\\cite\{([^}]+)\}', active) for key in group.split(',')}
assert keys == set(re.findall(r'@\w+\{([^,]+),', bib))
assert len(keys) == 17

backup_dir = ROOT / 'work' / 'backups'
backup_dir.mkdir(parents=True, exist_ok=True)
for path in (tex_path, bib_path):
    backup = backup_dir / (path.name + '.before-english-2026-11-01.bak')
    if backup.exists():
        raise FileExistsError(f'Backup already exists: {backup}')
    shutil.copy2(path, backup)

tex_path.write_text(text, encoding='utf-8', newline='\r\n')
bib_path.write_text(bib, encoding='utf-8', newline='\r\n')
print('Updated:', tex_path)
print('Updated:', bib_path)
print('English report: two active main sections, 17 references, unchanged labels and formatting settings.')
print('Turkish source and bibliography backups:', backup_dir)
