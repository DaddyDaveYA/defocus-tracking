# Public datasets of brightfield / transmitted-light images of spheres at known, labeled z (defocus)

Scope: downloadable datasets of spherical particles (ideally 50–150 µm; 10–50 µm and 150–300 µm partial) imaged at many known defocus positions in brightfield / phase / DIC / transmitted light, usable to train or test single-image z (signed distance from focus) regression. Reference setup: Zeiss Axiovert 200 inverted, 10x, FLIR Blackfly 2448x2048 color, brightfield, ~100 µm polystyrene-like and some magnetic spheres in a thin water layer, focus-knob z in 5–15 µm steps over about ±200 µm.

Search coverage (about 30 tool calls): Zenodo (REST API keyword queries: "brightfield defocus beads", "microspheres z-stack brightfield", "bead through-focus", "defocus particle tracking"), defocustracking.com, TU Ilmenau DPT Challenge, NIST PDR / data.gov, Figshare (via web search), Kaggle and Hugging Face (via web search; a direct HF API call failed with a connection reset), PMC data-availability sections, GitHub. Not directly searched, because of tool failures or call budget: BioImage Archive (EBI search API timed out), IDR, Cell Image Library, Dryad, OSF, Mendeley Data, PapersWithCode, and Google Dataset Search. Those are gaps, not confirmed-empty categories.

## Q1. Which matching datasets exist (beads/microspheres at known z, brightfield or transmitted light)?

### Takeaway
I found no public dataset of brightfield ~50–150 µm spheres at labeled defocus. The best real-data match is the NIST "reference focal plane" dataset: brightfield focus sweeps of about 27–30 µm ViaCheck beads, with z labeled in 7.5 µm steps over a span of hundreds of µm on a Cellometer A2K, and 1 µm steps over 25 µm on a Nikon Ti2. That is a partial match in the 10–50 µm class. Everything else is either small (about 3 µm) bead brightfield work whose reference stacks are not cleanly released, synthetic GDPT data (mostly fluorescence-style), or code-only repositories with no images.

### Cited Findings

**Candidate A: NIST, "Data Set for Establishing a Reference Focal Plane Using Machine Learning and Beads for Brightfield Imaging" (partial match, 10–50 µm class; best real-data find)**
- Landing page: https://data.nist.gov/od/id/mds2-2993; DOI 10.18434/mds2-2993; version 1.0.1, modified 2023-04-12. Authors: Chalfoun, Peskin, Ling, Sarkar, Halter, Elliott. License: NIST open license (https://www.nist.gov/open/license), public access — [NIST PDR metadata](https://data.nist.gov/rmm/records?@id=ark:/88434/mds2-2993)
- Files: 8 image ZIPs (about 0.36–6.4 GB each, about 12 GB total) plus count .txt ZIPs and a README. One archive is explicitly named "Data_Set_4_A2K-2_12JUN19_V100_Focus_Sweep _3_Brightnesses.zip". Direct links follow the pattern https://data.nist.gov/od/ds/ark:/88434/mds2-2993/<filename> — [NIST PDR metadata](https://data.nist.gov/rmm/records?@id=ark:/88434/mds2-2993)
- Formats: the A2K data sets are .tiff folders plus .txt live/dead counts, with 4 raw and 8 stored images per acquisition (including segmentation overlays). The Nikon data sets are .nd2 stacks that open in ImageJ — [NIST PDR metadata](https://data.nist.gov/rmm/records?@id=ark:/88434/mds2-2993)
- Beads: ViaCheck 100% viability control microspheres (Bangs Laboratories VC50B), about 27–30 µm diameter (18–20 px at 1.5 µm/px). Material is not stated in the article — [Chalfoun et al., Sci Rep 2024 (PMC10987482)](https://pmc.ncbi.nlm.nih.gov/articles/PMC10987482/)
- Imaging: brightfield on a Nexcelom Cellometer Auto2000 ("A2K", two units plus one from another lab) and on a Nikon Ti2 Eclipse widefield inverted microscope. Objective and NA are in the paper's supplement and were not retrieved — [PMC10987482](https://pmc.ncbi.nlm.nih.gov/articles/PMC10987482/)
- z sampling (Table 1): A2K training covers z 1200–1800 µm (instrument units) in 7.5 µm steps at 7 exposures (6–24 ms). A2K tests cover about 1380–1770 µm in 7.5 µm steps (one test at 30 µm). Nikon training and tests cover z 1–25 µm in 1 µm steps at 5 exposures. Two A2K test sets include cells alongside the beads — [PMC10987482](https://pmc.ncbi.nlm.nih.gov/articles/PMC10987482/)
- Labels: nominal instrument z in µm. The paper defines a signed ΔZ relative to a computed "reference effective focal plane", with positive meaning above and negative below, and trains a ResNet-18 regression on cropped bead images, so it is directly a single-image signed-z regression benchmark — [PMC10987482](https://pmc.ncbi.nlm.nih.gov/articles/PMC10987482/)
- Fit to our setup: bead diameter is about 3–4x smaller than ours, the optics differ (a cell counter, and a Nikon whose objective is unretrieved), the images are grayscale, and the A2K span of up to about 600 µm in 7.5 µm steps resembles our ±200 µm range at 5–15 µm steps. Many beads per frame. The README was not readable (HTTP 500), so the per-file z labeling convention is unverified.

**Candidate B: Lammertse et al. 2022, "Widely accessible method for 3D microflow mapping…" (Stony Brook; brightfield bead defocus with a deep-learning z regressor; small beads, data release unclear)**
- 3 µm polystyrene beads in water/glycerol, brightfield on an inverted Nikon Ti-E, 20x/0.45 NA ELWD with the correction ring deliberately mis-set to make the defocus pattern asymmetric, which removes the above/below-focus ambiguity — [PMC9246883](https://pmc.ncbi.nlm.nih.gov/articles/PMC9246883/)
- Reference stack: 54 µm span in 0.5 µm steps (110 z-levels), with z = 0 set by maximum Brenner gradient. The z model is a ResNet-50 regression (AutoKeras) — [PMC9246883](https://pmc.ncbi.nlm.nih.gov/articles/PMC9246883/)
- Data availability: pathline datasets are in Supplementary Files S2–S12, with a web GUI at https://www.stonybrook.edu/commcms/defocusing_3D_mapping/index.html. Code was stated to be at https://github.com/brouzes-lab-sbu-bme/3D_defocus_tracking — [PMC9246883](https://pmc.ncbi.nlm.nih.gov/articles/PMC9246883/). That GitHub URL returned HTTP 404 when fetched (2026-11-09), so the code and any reference images are UNVERIFIED or unavailable. The supplementary files appear to be trajectories, not raw labeled reference stacks (unverified).
- Fit: method-relevant (brightfield, signed z, CNN regression) but with particles about 30x smaller and a z range about 8x smaller.

**Candidate C: defocustracking.com datasets (Barnkob & Rossi; GDPT / DefocusTracker)**
- Five downloadable ZIPs, all CC BY-NC-SA 3.0: JP-EXF01-20 (synthetic; Barnkob & Rossi, Exp Fluids 2020), DT-WTE01-20 (synthetic work-through example), DT-WTE02-20 and DT-WTE03-20 (experimental work-through examples), and JP-MST01-21 (synthetic; the full set is available only from the authors). Links follow the pattern https://defocustracking.com/Datasets/<ID>.zip — [defocustracking.com/datasets](https://defocustracking.com/datasets/)
- The GDPT paper's datasets are synthetic (made with the MicroSIG generator), each with calibration images at known z. They have no field curvature or aberrations and are designed for SNR, density and background-gradient tests — [Barnkob & Rossi, arXiv 1912.01669](https://arxiv.org/pdf/1912.01669)
- WTE2 is experimental data from 3D flow inside an evaporating droplet — [DefocusTracker paper (ar5iv)](https://ar5iv.labs.arxiv.org/html/2102.03056). Particle size, imaging mode (likely fluorescence, UNVERIFIED), and z range were not stated on the pages read.
- Fit: useful as calibration-stack-plus-test format examples for defocus tracking, but most likely micron-scale, fluorescence-style particle images rather than 100 µm brightfield spheres (unverified per dataset).

**Candidate D: First Defocus Particle Tracking Challenge (TU Ilmenau / Univ. Bologna)**
- "Multi-Flavor Datasets": three synthetic datasets in several image-formation "flavors", including astigmatism, pinholes and shadowgraphy. Shadowgraphy is a transmitted-light, backlit mode. Download requires registration and the page gives no public link or license. Results are due 2026-05-15, with presentation in Lisbon in June–July 2026 — [TU Ilmenau challenge page](https://www.tu-ilmenau.de/defocus)
- Fit: the shadowgraphy flavor is the closest synthetic analogue to brightfield spheres, but particle size, z range and license are not published on the page. Access is registration-gated (not freely downloadable).

**Code-only or non-matching hits (no labeled-z sphere images found)**
- Zenodo 4724130, "Three dimensional bead tracking" (lcarlucc): MATLAB code that locates microspheres in 3D from off-focus brightfield images using a reference-image lookup table. The repo shows no reference images; users supply their own. MIT (GitHub) or "other-open" (Zenodo) — [Zenodo](https://zenodo.org/records/4724130); [GitHub](https://github.com/lcarlucc/Three-dimentional-bead-tracking)
- PSCount (Zenodo 18364078, about 800 MB per a third-party listing): 20 brightfield frames of polystyrene microspheres (87–224 per frame) with counts, for a 2D circle detector. Nothing I found indicates a z-stack — [microparticle-detector GitHub](https://github.com/HeQizhenJeff/microparticle-detector). The Zenodo record itself was not opened (UNVERIFIED).
- Zenodo 15088583, "Autofocus data" (Jia, Cambridge; CC BY 4.0; 31.5 GB): contains "Beads+magnification.zip" (6.8 GB) and "Brightfield.zip" (1.0 GB). The record gives no description of bead size, mode or z step; given the other files (TIRF, COS-7 fluorescence), the beads are probably fluorescent and sub-micron to small (UNVERIFIED) — [Zenodo](https://zenodo.org/records/15088583)
- Kovari et al. 2019, "Model-free 3D localization with precision estimates for brightfield-imaged particles" (Opt. Express 27:29875): a brightfield Mie-ring lookup-table z method. No dataset link was found — [Emory listing](https://physics.emory.edu/~weeks/abs/kovari.html)
- Magnetic-tweezers bead z-LUT tooling (MagTrack, GPL-3.0) includes a bead-image / z-LUT simulator, but I found no released real LUT image dataset — [MagTrack docs](https://magtrack.readthedocs.io/en/v0.7.3/)
- DefocusTrackerAI (arXiv 2606.00076): trained on synthetic defocused particle images and applied to fluorescence and shadowgraph experiments. The only repository link found is for the model (GitLab), not the data — [arXiv](https://arxiv.org/abs/2606.00076)

**Repository-by-repository status**
- Zenodo: no 50–150 µm brightfield sphere z-stack found across 4 API queries. The hits were code (4724130), cell z-stacks, and unrelated material — [Zenodo API "microspheres z-stack brightfield"](https://zenodo.org/api/records?q=microspheres+z-stack+brightfield&size=25); [Zenodo API "brightfield defocus beads"](https://zenodo.org/api/records?q=brightfield+defocus+beads&size=25). The quoted query "defocus particle tracking" returned 0 hits — [Zenodo API](https://zenodo.org/api/records?q=%22defocus+particle+tracking%22&size=25)
- Figshare: no matching bead or microsphere defocus dataset surfaced in web search — [search result context: Figshare brightfield lifespan dataset, unrelated](https://figshare.com/articles/dataset/Brightfield_Images_for_Cellular_Lifespan_Study/18444731)
- Kaggle: none surfaced in web search (Kaggle is poorly indexed by the search tool).
- Hugging Face: none for microscopy. The only defocus hit was ZEDD, a consumer-camera depth-from-defocus dataset — [HF ZEDD](https://huggingface.co/datasets/sczly/ZEDD)
- NIST PDR: Candidate A above.

### Inferences
- Within the requested 50–150 µm size class, the result is effectively empty: no public, freely downloadable brightfield (or phase/DIC) through-focus dataset of spheres that size with labeled z was found. The ~100 µm regime differs physically from the 3–30 µm datasets: geometric-optics lensing and ray-optics caustics dominate rather than Mie diffraction rings. Small-bead data would therefore likely need fine-tuning on our own stacks rather than direct transfer.
- The NIST set is the most usable external real-data benchmark for a "signed ΔZ from a single crop" regression pipeline, and it can test code paths and augmentation strategies. Its z step (7.5 µm) and span are close to ours even though the bead size and optics are not.
- Lammertse et al. show a practical trick relevant to our above-vs-below-focus ambiguity: deliberately introducing spherical aberration (mis-set correction collar, thick glass) to make defocus asymmetric. On an Axiovert 10x this would be a hardware choice, not a dataset.
- Synthetic generators (MicroSIG via the GDPT datasets, the MagTrack simulator) are an alternative to public data for pretraining, but they model small particles. A ray-tracing or Mie simulation of 100 µm polystyrene spheres would likely be needed for realistic synthetic pretraining.

### Gaps
- The NIST README (HTTP 500) and the supplementary optical details (objective/NA for the Nikon and A2K) were not retrieved. The exact filename-to-z mapping and the number of z positions per sweep are unverified. Estimates from Table 1: about 81 positions for the A2K training sweep and 25 for each Nikon sweep.
- defocustracking.com dataset-level metadata (particle size, mode, z range) was not listed on the datasets page. Downloading the ZIPs or reading the papers would be needed.
- Not searched directly: BioImage Archive (API timeout), IDR, Cell Image Library, Dryad, OSF, Mendeley Data, PapersWithCode, and Google Dataset Search. In-line digital holography datasets of colloidal spheres (Grier lab, holopy) were not found on Zenodo in one search, and they are a different imaging mode in any case.
- The Stony Brook GitHub repo (404) may have moved; I did not find a new location.

## Q2. Per-candidate specification summary (URL, size, material, mode, mag/NA, z range/step, count, format, license, match)

### Takeaway
Only one candidate (NIST) has real brightfield beads with labeled z that is freely downloadable. It is a partial size match (about 28 µm). The others are either a size mismatch, synthetic, registration-gated, or code-only.

### Cited Findings
| Candidate | URL | Particles | Mode | Mag/NA | z range / step | Count / size | Format | License | Match to our setup |
|---|---|---|---|---|---|---|---|---|---|
| NIST mds2-2993 | https://data.nist.gov/od/id/mds2-2993 | ViaCheck VC50B, about 27–30 µm, material not stated | Brightfield (Cellometer A2K; Nikon Ti2) | Not retrieved (supplement); 1.5 µm/px on A2K | A2K 1200–1800 µm, 7.5 µm step; Nikon 1–25 µm, 1 µm step; multiple exposures | 8 image sets, about 12 GB | TIFF (A2K), ND2 (Nikon), TXT counts | NIST open license | Partial: size 10–50 µm class; signed ΔZ labels; z step similar; optics differ; grayscale |
| Lammertse 2022 (Stony Brook) | https://pmc.ncbi.nlm.nih.gov/articles/PMC9246883/ | 3 µm polystyrene | Brightfield, deliberately aberrated | 20x/0.45 | 54 µm span, 0.5 µm step, 110 levels | Supplementary S2–S12 (trajectories); code repo 404 | Unverified | Article CC BY 4.0; data unverified | Weak: too small; method relevant |
| defocustracking.com | https://defocustracking.com/datasets/ | Not stated on page (synthetic plus 2 experimental) | Synthetic (MicroSIG); experimental likely fluorescence (unverified) | Not stated | Calibration stacks included (synthetic) | 5 ZIPs | ZIP of images | CC BY-NC-SA 3.0 | Weak: format exemplar only |
| DPT Challenge MFD | https://www.tu-ilmenau.de/defocus | Not stated | Synthetic astigmatic / pinhole / shadowgraphy | Not stated | Not stated | 3 datasets x flavors | Not stated | Not stated; registration needed | Weak/unknown; not freely downloadable |
| Zenodo 4724130 | https://zenodo.org/records/4724130 | n/a (code) | Brightfield LUT tracking code | n/a | n/a | No images | MATLAB | MIT / other-open | Code only |
| Zenodo 15088583 | https://zenodo.org/records/15088583 | "Beads" (undescribed) | Undescribed (Brightfield.zip present) | Not stated | Not stated | 31.5 GB total | ZIP | CC BY 4.0 | Unverified; probably fluorescent small beads |

(Sources for each row: as cited under Q1.)

### Inferences
- If only one external set is used for a sanity-check benchmark, it should be NIST mds2-2993. The "Focus Sweep" archive (about 361 MB) is the smallest entry point.

### Gaps
- The exact image counts per dataset and the per-image z metadata were not verified for any candidate; no archives were downloaded.

## Q3. Cells / organoids / droplets of similar size at known defocus (possible pretraining data)

### Takeaway
The strongest size-matched pretraining candidate is the Gomez et al. human-embryo time-lapse dataset: about 2.4M grayscale images of roughly 100–150 µm embryos (diameter not stated in the paper), in Hoffman modulation contrast, at 7 labeled focal planes (F-45 … F+45). Its labels are coarse (7 planes) and the µm units are not stated in the paper. Brightfield pathology autofocus datasets with signed defocus labels exist but involve flat tissue, not spheres.

### Cited Findings
- **Human embryo time-lapse (Gomez et al., Data in Brief 2022):** 704 videos, about 2.4M images, 7 focal planes (F0 plus F-45, F-30, F-15, F15, F30, F45), 16 annotated developmental phases — [PMC9120221](https://pmc.ncbi.nlm.nih.gov/articles/PMC9120221/)
  - Imaging: Embryoscope (Vitrolife), with a 635 nm LED through Hoffman modulation contrast optics, every 10–20 min. Grayscale JPEG, 500x500 px. The paper does not specify the objective, pixel size, plane spacing in µm, or embryo diameter — [PMC9120221](https://pmc.ncbi.nlm.nih.gov/articles/PMC9120221/)
  - Zenodo v1: https://zenodo.org/records/6390798, 62.8 GB. Per-plane archives are about 7–12 GB each (embryo_dataset_F-45.tar.gz, etc.). License on Zenodo: CC BY-NC-SA 4.0 (non-commercial). A newer version exists — [Zenodo 6390798](https://zenodo.org/records/6390798). A Hugging Face mirror cites Zenodo record 7912264 (v0.3) — [HF 1aurent/Human-Embryo-Timelapse](https://huggingface.co/datasets/1aurent/Human-Embryo-Timelapse). The data article itself is CC BY 4.0, which differs from the dataset license; the Zenodo license (CC BY-NC-SA 4.0) governs the data.
- **Pathology autofocus (brightfield, signed defocus labels, flat samples):** Jiang et al. 2018 (BOE 9:1601) built stacks of 41 images from -10 to +10 µm in 0.5 µm steps on 35 H&E slides and state that the about 12 GB set was released open-source. The download location was not confirmed — [PMC5905909](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909); defocus description via [arXiv 2003.06630](https://arxiv.org/pdf/2003.06630). SparseFocus (arXiv 2502.06452) reports about 1.32M pathology images at 101 defocus distances from -25 to +25 µm in 0.5 µm steps; public release is unverified — [arXiv 2502.06452](https://arxiv.org/pdf/2502.06452)
- **Coherent-LED single-shot autofocus (Pinkard et al., Optica 2019):** code (and possibly data) on Figshare, 45 MB, with download restrictions flagged — [Figshare 7453436](https://figshare.com/articles/Single-shot_autofocus_microscopy_using_deep_learning--code/7453436/1). A Pycro-Manager notebook describes collecting 34 z-slices x 12 positions x 2 channels — [pycro-manager docs](https://pycro-manager.readthedocs.io/en/latest/application_notebooks/Single_shot_autofocus_pycromanager.html)
- **Multiplane cells (Zenodo 4114086):** 810 images of CHO, U2OS and RPE1 cells, fluorescence and brightfield, 20x, 10 planes at 2 µm (about 18 µm span), CC BY 4.0 — [Zenodo API listing](https://zenodo.org/api/records?q=microspheres+z-stack+brightfield&size=25); [Zenodo record](https://zenodo.org/records/4114086)
- **Multifocal pollen (Zenodo 19830051):** 16,198 brightfield RGB images (3088x2064) of 16 pollen species, 3 focal planes per position (fp0–fp2, spacing not stated), CC BY 4.0. Pollen grains are roughly spherical and often 10–100 µm, but the z labels are ordinal only — [Zenodo API listing](https://zenodo.org/api/records?q=microspheres+z-stack+brightfield&size=25)
- **Organoids:** MultiOrg (brightfield organoids, 5x) released maximum projections rather than individual z-planes — [arXiv 2410.14612](https://arxiv.org/pdf/2410.14612). ISIS-BF-YOLO also uses minimum-intensity projections of z-stacks — [Zenodo API listing](https://zenodo.org/api/records?q=microspheres+z-stack+brightfield&size=25). Hydrogel 3D culture brightfield z-stacks (Incucyte, 10x; Zenodo 23944785, MIT) have an unstated z range — same listing.

### Inferences
- The embryo dataset is the only one found where object size (human zona-enclosed embryos are typically about 100–150 µm, from general knowledge rather than these sources) and transmitted-light defocus both resemble our problem. It is large enough for self-supervised or ordinal pretraining. However, its 7 planes in unstated (probably ±45 µm) units, its Hoffman contrast rather than brightfield, its non-spherical internal structure, and its non-commercial license limit its use for metric z regression.
- Pathology autofocus sets give metric signed-defocus labels at large scale but cover only about ±10–25 µm on flat tissue. They are useful at most for generic "defocus blur" pretraining, not for sphere-lensing cues over ±200 µm.
- Practically, a self-collected calibration set (focus-knob sweeps of our own spheres) remains necessary. The external data is best used for pipeline validation (NIST) and optional pretraining (embryo, pathology).

### Gaps
- The embryo focal-plane spacing in µm and the pixel size were not stated in the data paper. The Embryoscope documentation or the newer Zenodo version would need checking.
- The Jiang 2018 dataset download URL and the SparseFocus release status were not confirmed.
- No droplet or emulsion through-focus brightfield dataset with labeled z was found. The search for that category was limited (one query), and DefocusTrackerAI's spray/droplet data has no data link.
