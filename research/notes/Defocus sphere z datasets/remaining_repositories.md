# Remaining repositories and closest prior works: brightfield z-labeled images of 50–150 µm spheres

Scope: closes gaps left by the earlier search (Zenodo, Figshare, Kaggle, HF, defocustracking.com, NIST mds2-2993, Jiang 2018, Zenodo 6390798 were NOT re-searched). Target: brightfield or transmitted-light images of ~50–150 µm spheres at known, signed z, ideally through-focus sweeps. Search date: 2026-11-09. Most repository searches were run against the repositories' public JSON APIs (exact query strings are listed below), so "0 hits" means the API returned zero results for that string.

## Q1. Direct repository searches (BioImage Archive, IDR, Cell Image Library, Dryad, OSF, Mendeley Data, PapersWithCode, Google Dataset Search, KIT RADAR, DaRUS, TUdatalib)

### Takeaway
None of the repositories searched holds a public brightfield through-focus z-stack of 50–150 µm spheres with signed z labels. The closest real-image items are defocusing-PTV datasets from German fluid-mechanics groups: KIT RADAR (Kriegseis group, 3 datasets) and DaRUS (Stuttgart, shadowgraphy µPTV of droplet impact). Their particle sizes, illumination and whether they include calibration stacks are either unverified or don't fit (see below).

### Cited Findings
**BioImage Archive / BioStudies (API `ebi.ac.uk/biostudies/api/v1/BioImages/search`)**
- Unquoted queries ("microsphere defocus", "defocus particle", "focal stack beads", "bead z-stack brightfield") return hundreds of hits, but the top hits are all cryo-EM (EMPIAR) or cell-biology studies, e.g. EMPIAR-10078 "Volta phase plate with defocus cryo-EM dataset". These are irrelevant. — [BioStudies API search](https://www.ebi.ac.uk/biostudies/api/v1/BioImages/search?query=defocus%20particle)
- Quoted phrase queries returned **0 hits** for `"through-focus"`, `"focal stack"`, `"defocus" AND "microsphere"` and `"z-stack" AND "polystyrene beads" AND "brightfield"`. `"autofocus"` returned 41 hits, all spatial-transcriptomics or cell studies (e.g. S-BIAD4386 Xenium). — [BioStudies API search](https://www.ebi.ac.uk/biostudies/api/v1/BioImages/search?query=%22through-focus%22)
- The only bead-related hit is S-BSST622 "HyLFM-Net dataset: fluorescent beads". It is fluorescence light-field microscopy with small beads, not brightfield 100 µm spheres, and its sizes were not checked. — [BioStudies S-BSST622](https://www.ebi.ac.uk/biostudies/studies/S-BSST622)

**IDR (searchengine API `idr.openmicroscopy.org/searchengine/api/v1/resources/all/searchvalues/`)**
- **0 matches** for the values "bead", "beads", "microsphere", "defocus" and "z-stack". Caveat: this endpoint only matches key-value annotation values, not free text. IDR is curated around cell and tissue biology. — [IDR searchengine](https://idr.openmicroscopy.org/searchengine/api/v1/resources/all/searchvalues/?value=beads)

**Dryad (API `datadryad.org/api/v2/search`, which ANDs the terms)**
- **0 hits** for "defocus particle", "defocusing particle tracking", "particle tracking velocimetry microfluidic", "microrobot magnetic tracking", "z-stack beads" and "settling sphere". — [Dryad API](https://datadryad.org/api/v2/search?q=defocus%20particle)
- "defocus" alone gives 2 irrelevant hits: entangled-photon adaptive optics and simulated blur for depth perception. "defocusing" alone gives 2 more, one of which is doi:10.5061/dryad.s7h44j1mb "Deep learning-based autofocus method enhances image quality in light-sheet fluorescence microscopy" (fluorescence light-sheet, not relevant). — [Dryad API](https://datadryad.org/api/v2/search?q=defocusing)
- "microsphere" gives 16 hits, all materials chemistry (TiO2 and hydroxyapatite microspheres) or proteinoids. "microrobot" gives 5 hits, e.g. doi:10.5061/dryad.kd51c5bm7 "Fluidic torque-enabled object manipulation by microrobot collectives". None of these titles suggests z-labeled imaging data. — [Dryad API](https://datadryad.org/api/v2/search?q=microrobot)
- "sedimentation sphere microscope" gives 1 hit: doi:10.5061/dryad.j6q573nf8 "Active sinking particles: flow and transport dynamics due to sessile suspension feeders on sinking aggregates". This is marine-aggregate flow, not a z calibration. — [Dryad API](https://datadryad.org/api/v2/search?q=sedimentation%20sphere%20microscope)

**OSF (API `api.osf.io/v2/nodes/?filter[title]=`, title filter only)**
- **0 hits** for "defocus particle tracking", "through-focus beads", "microsphere z-stack" and "astigmatism particle tracking". — [OSF API](https://api.osf.io/v2/nodes/?filter%5Btitle%5D=defocus%20particle%20tracking)

**DataCite meta-search (API `api.datacite.org/dois`, resource type dataset)**
- DataCite indexes DOIs from Dryad, Mendeley Data, OSF, TUdatalib, DaRUS, KIT RADAR, 4TU, IEEE DataPort and others, so it serves as a proxy for repositories without a usable API.
- `"defocusing particle tracking"` returns 10 records. Besides the Figshare items already covered earlier (IDPT image sets 10.6084/m9.figshare.27486423; zipping actuator 10.6084/m9.figshare.30811601), it found the KIT RADAR and DaRUS items listed below. — [DataCite query](https://api.datacite.org/dois?query=%22defocusing%20particle%20tracking%22&resource-type-id=dataset)
- **0 hits** for: `"astigmatic particle tracking"`, `"general defocusing particle tracking"`, `"ball lens" AND particle`, `"shadowgraphy" AND calibration AND particle`, `"focal stack" AND (bead OR microsphere)`, `"z-stack" AND microsphere AND brightfield`, `microrobot AND (depth OR "z position" OR defocus)`, `"defocus" AND "particle" AND brightfield`, and `"digital holographic" AND microsphere AND calibration`. — [DataCite API](https://api.datacite.org/dois?query=%22ball%20lens%22%20AND%20particle&resource-type-id=dataset)
- `"through-focus" AND (bead OR particle OR sphere)` returns 7 irrelevant hits, the closest being 4TU 10.4121/b47dff09-... (Richardson–Lucy deconvolution noise data). `"autofocus" AND (bead OR microsphere OR particle) AND dataset` returns Zenodo 10.5281/zenodo.19349028 "Quantitative evaluation of LED based optical autofocus module" (2026). Its contents were not checked. — [DataCite API](https://api.datacite.org/dois?query=%22autofocus%22%20AND%20(bead%20OR%20microsphere%20OR%20particle)%20AND%20dataset&resource-type-id=dataset)
- `"defocus" AND (particle OR microsphere OR bead)` returns 107 hits, mostly cryo-EM. One relevant item: IEEE DataPort 10.21227/62g2-xm25, "Physics-Guided Defocus-Aware Particle-Field Reconstruction for Particle-Size Measurement in Industrial Crystallization" (2026, CC BY 4.0). It is **synthetic** defocused particle images with axial-position and apparent-defocus annotations, released only as a partial subset. — [IEEE DataPort](https://ieee-dataport.org/documents/physics-guided-defocus-aware-particle-field-reconstruction-particle-size-measurement)

**KIT RADAR (Karlsruhe; found via DataCite)**
- 10.35097/0qhfquswbwpm26b4, "Defocusing Particle Tracking Velocimetry in Thin Annular Rotor-Stator Gaps": Lange and Kriegseis, 2026, CC BY-SA 4.0, a 2.2 GB tar. The description only says that details are in the README. — [KIT RADAR](https://radar.kit.edu/radar/en/dataset/0qhfquswbwpm26b4)
- 10.35097/1333, "Particle Detection by means of Neural Networks and Synthetic Training Data Refinement in DPTV (data)": Dreisbach, Leister, Probst, Friederich, Stroh and Kriegseis, 2023, CC BY 4.0, 4.2 GB. It contains annotated DPTV images and unannotated particle images, plus trained networks, with code on GitHub (MaxDreisbach/DPTV_ML_Particle_detection). — [KIT RADAR](https://radar.kit.edu/radar/en/dataset/OuMtuIbiNLsGIrYp)
- 10.35097/1427, "Deep Learning and Hybrid Approach for Particle Detection in DPTV - used Research Data": Sax, Dreisbach, Kriegseis and Leister, 2023, CC BY-NC-ND 4.0, 1.5 GB. — [KIT RADAR](https://radar.kit.edu/radar/en/dataset/eRJeGlAAqXZNHtBP)

**DaRUS (Stuttgart Dataverse API)**
- 10.18419/DARUS-5798, "Replication Data for: Defocused Shadowgraphy μPTV for Analyzing the Spreading Mechanism of an Impacting Droplet onto a Thin Liquid Film" (Molina Vogelsang, 2026, CC BY 4.0; paper in Atomization and Sprays 36(5):23–47, DOI 10.1615/AtomizSpr.2026064053). It has 318 files, including 252 raw TIFF images of about 1 MB each in `experimental_images` (for example `20250605_Exp_001405_100.tif` and a background frame).
  - The README says the raw TIFFs are the "bottom view through the liquid film, used for particle tracking and calibration" for experiments 1405 and 1420.
  - The rest is processed velocity and height data (.mat/.csv).
  - The README excerpt I read gives no z labels for individual images, and no particle diameter. — [DaRUS-5798](https://darus.uni-stuttgart.de/citation?persistentId=doi:10.18419/DARUS-5798)
- Other DaRUS hits, all off-target (none are microscope z-calibration of spheres):
  - "defocus particle" returned 78 hits, e.g. DARUS-5597 "Effect of Particle Shape on their Trajectories in Particle Laden Flows".
  - "shadowgraphy" returned 12 hits, mostly spray and droplet work.
  - "astigmatism particle tracking" returned 4D-PTV and Lagrangian-sensor code. — [DaRUS search API](https://darus.uni-stuttgart.de/api/search?q=shadowgraphy&type=dataset)

**TUdatalib (TU Darmstadt, DSpace API)**
- **0 hits** for "astigmatism" and "defocus". "particle tracking" returned 11 hits, none relevant (IC-engine boundary layer, chromatin tracking, etc.). — [TUdatalib API](https://tudatalib.ulb.tu-darmstadt.de/server/api/discover/search/objects?query=astigmatism)
- "Hussong" returned 14 hits, all on drop impact, ice and snow, airfoils and gravure printing (e.g. tudatalib/3431 "An imaging technique for determining the volume fraction of two-component droplets"). **None is an APTV or Ball-Lens calibration dataset.** — [TUdatalib API](https://tudatalib.ulb.tu-darmstadt.de/server/api/discover/search/objects?query=Hussong)

### Inferences
- The KIT RADAR DPTV sets are the most promising "real defocused particle images" outside Figshare. However, DPTV in the Kriegseis group typically uses small fluorescent tracers, so they probably do not match 100 µm brightfield spheres. This is unverified; the READMEs were not opened.
- DaRUS-5798 is shadowgraphy, a backlit transmitted-light method close to brightfield. The raw frames are experiment frames rather than a labeled through-focus sweep, so they are of limited use as z ground truth unless the README defines a calibration subset.
- Across all the repositories queried, a public brightfield through-focus dataset of 50–150 µm spheres with signed z does not appear to exist. Building our own calibration set remains necessary.

### Gaps
- **Cell Image Library:** not queried, because I ran out of budget and it has no simple JSON search.
- **Google Dataset Search:** not queried; the page is JavaScript-only and could not be fetched. DataCite was used as a partial substitute.
- **PapersWithCode datasets:** not queried. I did not verify the site's current status, so it is uncovered.
- **Mendeley Data:** the search API (`data.mendeley.com/api/research-data/search`) returned no parseable results for all 5 queries, so this result is **inconclusive**, not a confirmed empty. DataCite (which indexes Mendeley DOIs) found no Mendeley hits for the queries above.
- **KIT RADAR** was searched only via DataCite, not its own search UI.
- Particle sizes and illumination in KIT 10.35097/0qhfquswbwpm26b4, /1333 and /1427, and the particle diameter in DaRUS-5798, are **unverified**.

## Q2. Ball-Lens APTV (Brockmann, Kazerooni, Brandt, Hussong, Exp Fluids 61:67, 2020) and follow-ups

### Takeaway
The paper is open access (CC BY via Projekt DEAL), and copies are on Springer and TUprints. No data availability statement, supplementary dataset, code or TUdatalib record for its calibration images was found. Its calibration is exactly the kind of data we need: wall-attached 60 and 124 µm transparent particles, backlit, scanned in z in 1 µm steps over about 500 µm with a traverse. The 2021 follow-up uses fluorescent labelling, also has no released data, and the group's TUdatalib holdings contain no APTV data.

### Cited Findings
- The full title is "Utilizing the ball lens effect for astigmatism particle tracking velocimetry", Exp Fluids 61:67 (2020), DOI 10.1007/s00348-020-2900-5. It is hosted on TUprints, where the PDF is s00348-020-2900-5.pdf. — [TUprints 23900](https://tuprints.ulb.tu-darmstadt.de/23900)
- The PDF carries "Open Access funding provided by Projekt DEAL" and a CC BY licence statement. The text I extracted has no "data availability" statement, no mention of data "on request", and no repository or GitHub link. Caveat: 3 of 19 PDF pages failed text extraction. — [Springer PDF](https://link.springer.com/content/pdf/10.1007/s00348-020-2900-5.pdf)
- **Setup** — [Springer PDF](https://link.springer.com/content/pdf/10.1007/s00348-020-2900-5.pdf):
  - Nikon Eclipse LV100 microscope with continuous backlight illumination. The Fig. 1 caption lists a mercury lamp and an x, y, z-traverse.
  - Nikon CFI60 objectives at 10× and 20×.
  - A cylindrical lens (f = 200 mm) in front of the sensor.
  - Two cameras: a Phantom Miro Lab 110 (20 µm pixels) and a LaVision Imager ProSX 5M (2456×2058, 3.45 µm pixels).
  - The method targets dp > 30 µm and M > 10×.
- **Calibration** — [Springer PDF](https://link.springer.com/content/pdf/10.1007/s00348-020-2900-5.pdf):
  - Wall-attached particles are "scanned in 1 μm steps typically" over a range of 500 µm.
  - Fig. 3 shows particle images versus depth z for a 60 µm PMMA particle at M = 20× in 25 wt% glycerol–water, spanning −75 µm < z < +75 µm (signed z).
  - The tables report results for dp = 60 µm and 124 µm at 10× and 20× in 0, 25 and 50 wt% glycerol.
  - Best σz/dp is 1.8% for 124 µm at 20×.
- **Follow-up 1:** Brockmann and Hussong, "On the calibration of Astigmatism particle tracking velocimetry for suspensions of different volume fractions", Exp Fluids 62:23 (2021), DOI 10.1007/s00348-020-03120-4, open access (Projekt DEAL, CC BY). It uses 60 µm PMMA particles in a refractive-index-matched suspension, with fewer than 0.01% of particles fluorescently labelled. The setup is laser plus dichroic mirror (fluorescence, not brightfield), and calibration scans are in 1 µm steps over 1000 µm. The extracted text has no data availability statement. — [TUprints 23464](https://tuprints.ulb.tu-darmstadt.de/23464); [Springer PDF](https://link.springer.com/content/pdf/10.1007/s00348-020-03120-4.pdf)
- **Follow-up 2:** Brockmann, Symanczyk, Ennayar and Hussong extend APTV to polydisperse suspensions. TUprints lists it as a 2025 secondary publication. — [TUprints 28502](https://tuprints.ulb.tu-darmstadt.de/id/eprint/28502)
- **Brockmann's dissertation** is on TUprints (Dissertation_Philipp_Brockmann_Einreichung.pdf). — [TUprints PDF link](https://tuprints.ulb.tu-darmstadt.de/23226/1/Dissertation_Philipp_Brockmann_Einreichung.pdf)
- A TUdatalib search for "Hussong" shows 14 group datasets, none on APTV or Ball-Lens; "astigmatism" and "defocus" both return 0. DataCite `Hussong AND particle` shows only ice-particle impact and granular-ice datasets (Zenodo 10.5281/zenodo.7998593; tudatalib-579.2). — [TUdatalib API](https://tudatalib.ulb.tu-darmstadt.de/server/api/discover/search/objects?query=Hussong); [DataCite](https://api.datacite.org/dois?query=Hussong%20AND%20particle&resource-type-id=dataset)

### Inferences
- The Ball-Lens APTV calibration scans (124 µm and 60 µm transparent spheres, backlit, 1 µm z-steps, ±250 µm) are the closest physical analogue to our setup. They are not public, so the realistic route is an email request to the Hussong group (TU Darmstadt SLA) or Brockmann. Note that their images include a cylindrical lens (astigmatism), so they would not match our stigmatic Axiovert images directly.
- Their ball-lens focal-point physics (focal length fp ≈ 138 µm for 60 µm PMMA in water, approximately linear in dp) is directly relevant to the bright-spot behaviour we will see with ~100 µm transparent spheres in brightfield. Magnetic, opaque spheres will not show this effect. — [Springer PDF](https://link.springer.com/content/pdf/10.1007/s00348-020-2900-5.pdf)

### Gaps
- The dissertation PDF download returned an HTML bot-check page (Anubis), so its contents (for example any data appendix) were not checked.
- The data availability of TUprints 28502 (polydisperse follow-up) was not checked.
- There may be a GitHub repository from the Hussong group, but GitHub was not searched; it is unverified.

## Q3. Brightfield z-labeled large-particle data from sedimentation, magnetic microrobot (Nelson ETH, Sitti MPI, Zhang CUHK, Diller CMU) or micro-assembly labs

### Takeaway
No released brightfield z-labeled dataset of large spheres from sedimentation or magnetic-microrobot labs was found. The only public microrobot depth dataset found is OTMR (optical, not magnetic, microrobots at 100× with piezo-set depth labels), from Lan Wei and Dandan Zhang. This is presumably not the CUHK Li Zhang group; the affiliation was not checked.

### Cited Findings
- **OTMR (OpTical MicroRobot dataset), arXiv:2505.18303 (May 2025):** 232,881 images, 18 microrobot types, 176 poses, hosted at lannwei.github.io/Optical-Microrobot-Database. — [arXiv HTML](https://arxiv.org/html/2505.18303v1)
  - Imaging: Nikon Ti, 100× oil objective, Basler camera, 678×488 frames. The illumination mode is not stated.
  - Samples: two-photon-printed IP-L 780 robots, some of which include spheres.
  - Depth labels: set by a piezo stage and defined as the distance between the robot's reference plane and the focal plane. The sign convention and step size are not stated, and no dataset licence is stated.
- A related physics-informed depth estimation paper (arXiv:2509.02343, Wei, Genoud and Zhang) uses focus metrics on optical microrobots; it was not checked for data. — [arXiv 2509.02343](https://arxiv.org/abs/2509.02343)
- No magnetic-microrobot z-labeled dataset turned up in web search, and the DataCite query `microrobot AND (depth OR "z position" OR defocus)` returned 0. Dryad "microrobot" returned 5 non-imaging-calibration datasets. — [DataCite](https://api.datacite.org/dois?query=microrobot%20AND%20(depth%20OR%20%22z%20position%22%20OR%20defocus)&resource-type-id=dataset); [Dryad API](https://datadryad.org/api/v2/search?q=microrobot)
- Sedimentation queries returned nothing relevant: DataCite `"particle tracking" AND (sedimentation OR settling) AND microscop*` gave 1 organoid-confinement dataset, Dryad "settling sphere" gave 0, and Dryad "sedimentation sphere microscope" gave 1 marine-aggregate dataset. — [DataCite](https://api.datacite.org/dois?query=%22particle%20tracking%22%20AND%20(sedimentation%20OR%20settling)%20AND%20microscop*&resource-type-id=dataset)

### Inferences
- OTMR is mainly useful as a methodological precedent: piezo-labelled depth relative to the focal plane, learning-based depth regression from defocus. It is not a source of 100 µm sphere data, because it uses 100× oil and small 2PP structures.
- The magnetic-microrobot labs named do not appear to publish z-labeled brightfield calibration sets in DOI-minting repositories.

### Gaps
- I did not systematically search the lab websites or GitHub organisations of Nelson (ETH MSRL), Sitti (MPI-IS), Zhang (CUHK) or Diller (CMU), so their data status is **unverified**.
- Micro-assembly labs were not specifically searched.
- The 2018 IROS paper "Depth Estimation of Optically Transparent Microrobots Using Convolutional and Recurrent Neural Networks" (surfaced via AMiner) was not checked for released data. — [AMiner](https://www.aminer.org/pub/5c38b5463a55acc9e54e1b6b/depth-estimation-of-optically-transparent-microrobots-using-convolutional-and-recurrent-neural-networks)
