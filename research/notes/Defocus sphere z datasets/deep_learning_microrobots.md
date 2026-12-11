# Deep-learning depth-from-defocus for microscopy objects, autofocus/defocus-distance datasets, and microrobot 3D tracking datasets

Context for reuse judgement: our setup is a Zeiss Axiovert 200 with a 10x objective, brightfield, a FLIR Blackfly 2448x2048 color camera, and 50–150 µm spheres (some magnetic) in a thin water layer. z comes from the focus knob in 5–15 µm steps over ±200 µm, and we want signed z.

Research budget note: about 18 tool calls. Several items below are marked UNVERIFIED where I could not open the primary page.

## Q1. Microscopy autofocus / defocus-distance datasets (Jiang 2018, Pinkard 2019, Yang 2018, DeepFocus, others)

### Takeaway
The only dataset in this group with a verified public link and signed defocus labels is Jiang et al. 2018 (figshare, about 12 GB). It covers H&E tissue at 20x/0.75 NA over only ±10 µm in 0.5 µm steps, so it does not match our objects or z range. Pinkard 2019 has public code but I found no public training data. The Google/Yang 2018 work uses BBBC006 fluorescence stacks with unsigned focus-quality classes.

### Cited Findings
**Jiang et al. 2018, "Transform- and multi-domain deep learning for single-frame rapid autofocusing in whole slide imaging", Biomed. Opt. Express 9(4):1601 (doi 10.1364/BOE.9.001601)**
- Dataset link: https://doi.org/10.6084/m9.figshare.5936881. Verified: the DOI resolves to the figshare record "Data set for Auto-focusing" (figshare.com/articles/Data_set_for_Auto-focusing/5936881). — [PMC full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909); [figshare DOI](https://doi.org/10.6084/m9.figshare.5936881)
- Size about 12 GB. About 130,000 training images, each 5-MP frame tiled into 224x224 patches. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909)
- Optics: 20x/0.75 NA objective on a Nikon Eclipse motorized microscope. A 10x/0.3 NA objective was tested only qualitatively. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909)
- Illumination: transmitted light in three configurations (incoherent Köhler, dual-LED, single-LED partially coherent). — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909)
- Samples: 35 H&E-stained human pathology slides, plus an independent skin-tissue test set. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909)
- z range and step: −10 to +10 µm in 0.5 µm steps (41 planes per stack). Signed defocus is predicted, and filenames encode sign (e.g., "defocus-650" = −650 nm). — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909)
- Accuracy: focusing error about 0.5 µm, inside the 0.8 µm DOF. Transform-domain inputs gave at least 3x lower error than spatial-only inputs. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5905909)
- License: not captured. The figshare page was not fully loaded, and figshare usually defaults to CC BY 4.0 (UNVERIFIED).
- The same group later released OpenWSI material on Optica's figshare (single-frame autofocus WSI). Contents not checked. — [Optica figshare collection](https://opticapublishing.figshare.com/collections/OpenWSI_an_open-source_low-cost_and_high-throughput_whole_slide_imaging_system_via_single-frame_autofocusing/4644365)

**Pinkard et al. 2019, "Deep learning for single-shot autofocus microscopy", Optica 6:794 (doi 10.1364/OPTICA.6.000794)**
- Method: one or a few off-axis LEDs are added to the microscope, and a "fully connected Fourier neural network" predicts focus correction from a single image. — [Berkeley tech report](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2019/EECS-2019-161.html); [Fletcher Lab](https://fletchlab.berkeley.edu/deep-learning-for-single-shot-autofocus-microscopy/)
- Code is public as a 45 MB zip ("DeepAF"). — [figshare code](https://figshare.com/articles/Single-shot_autofocus_microscopy_using_deep_learning--code/7453436/1)
- Pycro-manager has a notebook that reproduces the data collection. Its example data is a 34 z × 12 xy × 2 channel stack at 512x512 (one off-axis-LED channel, one incoherent transmitted-light channel), loaded from a local path. No download URL is given. — [pycro-manager notebook](https://pycro-manager.readthedocs.io/en/latest/application_notebooks/Single_shot_autofocus_pycromanager.html)
- I found no public Zenodo or figshare training dataset for Pinkard 2019. — [search; Strobe page](https://strobe.colorado.edu/publication/deep-learning-single-shot-autofocus-microscopy)

**Yang et al. 2018, "Assessing microscope image focus quality with deep learning", BMC Bioinformatics 19 (doi 10.1186/s12859-018-2087-4), Google**
- Code is in the Google `microscopeimagequality` repo (mirror shown). The pretrained model ships in Fiji and CellProfiler. — [gitee mirror of google/microscopeimagequality](https://gitee.com/mirrors_google/microscopeimagequality); [ImageJ wiki](https://imagej.net/imagej-wiki-static/2018-03-16_-_Classifying_microscope_image_focus_quality_with_deep_learning)
- Training data: the 384 most in-focus images from BBBC006 focal stacks (U2OS cells, Hoechst stain, i.e. fluorescence), with defocus synthesized. Output is ordered focus-quality classes on 84x84 patches, not signed z. — [MIT DSpace](https://dspace.mit.edu/handle/1721.1/114668); [typeset PDF](https://typeset.io/pdf/assessing-microscope-image-focus-quality-with-deep-learning-4ovd45p22o.pdf)

**Others found**
- Deep-R (Ozcan group, "Single-shot autofocusing of microscopy images using deep learning") has a TIB dataset record with DOI 10.57702/zlosww3d. Contents and z range were not verified. — [TIB record](https://service.tib.eu/ldmservice/dataset/1ef43e40-9836-4a19-be03-4885dea72117)
- An IEEE DataPort microscopy autofocus dataset has 240 focal stacks, one folder per stack. Modality and magnification were not verified, and DataPort may require login. — [IEEE DataPort](https://ieee-dataport.org/node/11414)
- DeepFocus (Senaras et al. 2018, PLoS One, WSI focus detection) and FocusPath / TCGA@Focus (FocusLiteNN) are known from prior knowledge only. I did not verify their links in this session (UNVERIFIED).
- A robust optical autofocus system trained CNNs on experimentally acquired through-focus z-stacks of back-reflected laser images (bioRxiv 2021). This is a reflection-laser modality, not object images. — [bioRxiv](https://www.biorxiv.org/content/10.1101/2021.03.05.431171.full.pdf)

### Inferences
- None of these datasets fits our task directly. They are slide or cell textures at 20x or above with a z range of about ±10 µm. Our task is isolated 50–150 µm spheres at 10x over ±200 µm, where the defocus signature is dominated by the sphere's lensing and shadow ring rather than tissue texture.
- Measured in depth-of-field units, Jiang's ±10 µm is about ±12 DOF. Our ±200 µm at 10x (DOF on the order of 8–10 µm for NA ≈ 0.25–0.3, my estimate) is about ±20–25 DOF. The relative range is comparable, but the image statistics are not.
- The Jiang dataset is at most useful for pretraining or as a sanity benchmark of an architecture (e.g., testing whether Fourier or multi-domain inputs help with sign disambiguation). It should not be a train or test set for spheres.
- Jiang's finding that transform-domain inputs gave at least 3x lower error, and that the sign comes from axial PSF asymmetry, is a transferable design idea.

### Gaps
- License text for figshare 5936881 was not read.
- Pinkard 2019 training data: I could not find out whether it was ever released. Checking the Optica paper's data statement or contacting the Waller lab would be needed.
- DeepFocus, FocusPath and Deep-R dataset contents and links were not opened.

## Q2. Deep-learning 3D tracking of microrobots / microparticles from defocus: did they release data?

### Takeaway
The only microrobot depth dataset I could verify as public is OTMR (Wei and Zhang, Imperial, MARSS 2025): 232,881 images of 18 optical-tweezer microrobot designs at 100x oil, hosted on Hugging Face. Its depth range is limited to the microrobot's own vertical extent, so it is far from our 10x, ±200 µm, 50–150 µm sphere regime. The earlier Grammatikopoulou/Yang and Zhang works do not show public data in what I found.

### Cited Findings
**OTMR, "A Dataset and Benchmarks for Deep Learning-Based Optical Microrobot Pose and Depth Perception" (arXiv 2505.18303, MARSS 2025; L. Wei, D. Zhang, Imperial College)**
- 232,881 images covering 18 microrobot types and 176 poses. Raw frames are 678×488, with ROIs at 256×256. — [arXiv](https://arxiv.org/html/2505.18303)
- Imaging: Nikon Ti, 100x oil immersion objective, Basler high-speed CCD. The contrast mode is not named. — [arXiv](https://arxiv.org/html/2505.18303)
- Depth is defined as the distance between the microrobot reference plane and the focal plane, set by a piezo stage in steps or continuous motion. The "motion range was limited to remain within the vertical extent of the microrobot." No numeric range or step and no sign convention were stated. — [arXiv](https://arxiv.org/html/2505.18303)
- Benchmarks: CNN, VGG16, ResNet18/50, EfficientNet, MobileNetV2, ViT and a NAS-CNN. The best depth MSE per robot ranged from 0.011 to 0.232 (units as given in the table, µm). — [arXiv](https://arxiv.org/html/2505.18303)
- Hosting: the project site links https://huggingface.co/datasets/Lan-2025/OpticalMicrorobot and code at https://github.com/LannWei/Optical-Microrobot-Database. Raw OT videos are available on request (d.zhang17@imperial.ac.uk). No license is stated. My direct fetch of the Hugging Face page failed (connection reset), so its file contents were not inspected. — [project site](https://lannwei.github.io/Optical-Microrobot-Database/)
- A follow-up, "Physics-informed ML with adaptive grids for optical microrobot depth estimation" (arXiv 2509.02343), adds focus cues (entropy, LoG, gradient sharpness) to deep networks. It uses about 5,000 frames at 678×488, which appear to come from the OTMR setup. — [arXiv 2509.02343](https://arxiv.org/html/2509.02343)

**Grammatikopoulou & Yang (Imperial Hamlyn Centre)**
- "Depth Estimation of Optically Transparent Microrobots Using Convolutional and Recurrent Neural Networks" (IROS 2018, with Lin Zhang) and "Three-Dimensional Pose Estimation of Optically Transparent Microrobots" (IEEE RA-L 2020) use CNN and CNN+LSTM for depth and pose of optical-tweezer microrobots. — [Imperial Spiral](https://spiral.imperial.ac.uk/entities/publication/06a4ec02-4b61-4992-838f-abbb524076b6); [optical tweezers blog summary](https://opticaltweezers.blogspot.com/2019/11/three-dimensional-pose-estimation-of.html)
- I found no data release for these. OTMR describes itself as the first public dataset of this kind, which suggests the earlier data were not public. — [arXiv 2505.18303](https://arxiv.org/html/2505.18303)

**Zhang et al. 2020, "Data-Driven Microscopic Pose and Depth Estimation for Optical Microrobot Manipulation", ACS Photonics**
- Uses focus measures with Gaussian process regression and a deep residual network for pose and depth. I did not confirm any data release. — [ACS Photonics](https://pubs.acs.org/doi/10.1021/acsphotonics.0c00997)

**Optical-tweezer bead axial localisation with CNNs**
- A residual network gives axial localisation of trapped microspheres in reflected and transmitted illumination (PubMed 37157400). I did not confirm a data release. — [PubMed](https://pubmed.ncbi.nlm.nih.gov/37157400/)
- A dual-focal-plane CNN regression for nanometric axial localisation (arXiv 2505.14754) reports precision at image offsets of 250, 500 and 750 nm. The scale is sub-micron, and I did not confirm a data release. — [arXiv 2505.14754](https://arxiv.org/html/2505.14754)
- Classical baseline: constant-force axial optical tweezers measure axial position from the size of the defocused brightfield bead image, with about 5% axial error. — [PMC2711482](https://pmc.ncbi.nlm.nih.gov/articles/PMC2711482/)

**Simulation toolkits (not datasets)**
- DeepTrack 2.0 (Midtvedt, Volpe lab) is a Python package for simulating microscopy images for training. It includes a brightfield particle-distinguishing tutorial and a 3D tracking example. I did not confirm whether a Mie-sphere scatterer is included. — [GitHub](https://github.com/BenjaminMidtvedt/DeepTrack-2.0); [PyPI](https://pypi.org/project/deeptrack/0.11.0)

**Magnetic microrobot 3D tracking (METU)**
- A METU thesis, "Deep Learning-based 3D Magnetic Microrobot Tracking", exists, and the search snippet indicates MRI-based imaging of a 500 µm ferromagnetic chrome-steel-core microrobot. My fetch timed out, so the details and any data release are UNVERIFIED. — [METU open archive](https://open.metu.edu.tr/bitstream/handle/11511/116596/index.pdf)

### Inferences
- OTMR is the only directly downloadable microrobot depth set I found. Its 100x oil optics, microrobots on the order of tens of µm or smaller, and depth range within the robot's own height make it unsuitable as training data for ±200 µm at 10x. It could serve as a methods or benchmark-protocol reference, for example for its 8-model comparison and ROI cropping pipeline.
- Most microrobot or bead z-estimation works train on their own calibration stacks, which is essentially our approach (focus-knob z-stacks). Simulation via DeepTrack or a custom ray or Mie model is the common way to augment such data.

### Gaps
- OTMR file contents, label units and sign convention were not checked because the Hugging Face fetch failed.
- I found no Nelson-lab (ETH) or Sitti-lab dataset for brightfield defocus z of magnetic microrobots. None turned up in the searches, which is not proof of absence.
- "DeepZ" was not specifically searched within budget.

## Q3. Any public microrobot tracking dataset (2D or 3D), especially magnetic microrobots/spheres 10–500 µm

### Takeaway
Public microrobot datasets are scarce. I found two: OTMR (optical microscope, optical-tweezer microrobots, verified site) and USMicroMagSet (B-mode ultrasound images of magnetic microrobots, more than 40,000 samples, link not verified). Neither is brightfield-defocus of 50–150 µm magnetic spheres.

### Cited Findings
- USMicroMagSet is described as the first publicly available B-mode ultrasound dataset of microrobots with accurate annotations: more than 40,000 samples across a range of sizes and shapes, used for detection and tracking benchmarks. I did not retrieve a download link or license. — [ResearchGate](https://www.researchgate.net/publication/369826089_USMicroMagSet_Using_deep_learning_analysis_to_benchmark_the_performance_of_microrobots_in_ultrasound_images)
- "Magnetic-Controlled Microrobot: Real-Time Detection and Tracking through Deep Learning Approaches" (Micromachines 2024, 15(6):756) does 2D deep-learning detection and tracking. I did not verify a public dataset. — [MDPI DOI](http://dx.doi.org/10.3390/mi15060756)
- A photoacoustic closed-loop control study (bioRxiv 2025) curated a custom microrobot dataset. A 2026 bimanual micromanipulation paper built a 1,500-image instance-segmentation set. Neither stated a public release in the snippets. — [bioRxiv](https://www.biorxiv.org/content/10.1101/2025.08.13.670011v1.full); [arXiv 2603.14388](https://arxiv.org/pdf/2603.14388)
- OTMR (see Q2) is public on Hugging Face via the project site. — [project site](https://lannwei.github.io/Optical-Microrobot-Database/)

### Inferences
- A public brightfield dataset of magnetic microspheres around 100 µm with signed z labels would be novel. Releasing ours (e.g., on Zenodo) could be a contribution.

### Gaps
- USMicroMagSet hosting URL and license were not confirmed.
- No Kaggle or Papers with Code search was done within budget.

## Q4. Depth-from-defocus datasets for droplets/bubbles/large particles (shadowgraphy, backlit) with known z

### Takeaway
Droplet depth-from-defocus networks are trained almost entirely on synthetic or rendered shadowgraph images, and I found no public real backlit droplet dataset with ground-truth z. The defocusing-PTV community (Barnkob and Rossi) offers synthetic benchmark datasets via defocustracking.com. These are tracer-particle defocus patterns, not 100 µm spheres.

### Cited Findings
- Astigmatic shadowgraphy with deep learning (YOLO detection plus a modified VGG16 regressing z and diameter) was trained only on calibrated synthetic images. It reports about 0.15 mm depth uncertainty over a 4 mm range and 2.4 µm diameter uncertainty for 20–100 µm droplets. Astigmatism resolves the sign ambiguity. I did not confirm a data release. — [Research Square](https://www.researchsquare.com/article/rs-10974803/v1); [ResearchGate](https://www.researchgate.net/publication/414552933_On_the_Determination_of_Diameter_and_3D_Position_of_Spray_Droplets_Using_Astigmatic_Shadowgraphy_and_Deep_Learning)
- "Depth from defocus technique: a simple calibration-free approach for dispersion size measurement" is a related arXiv paper. — [arXiv 2307.10678](https://arxiv.org/pdf/2307.10678)
- "Three-dimensional measurement of the droplets out of focus in shadowgraphy systems via deep learning-based image-processing method" (Physics of Fluids 34:073301, 2022). The search summary said it trains on computer-graphics data and reaches under 1 mm depth error for droplets above 1 mm, but the abstract was not opened. — [AIP](https://pubs.aip.org/aip/pof/article-abstract/34/7/073301/2846826/Three-dimensional-measurement-of-the-droplets-out?redirectedFrom=fulltext)
- Correction: the search engine linked that work to the GitHub repo xytmhy/DID-ANet-Defocus-Deblurring. On inspection, that repo's "DED" dataset is a real-scene Lytro light-field defocus/deblurring dataset with no droplets and no depth range stated (Google Drive link, MIT-licensed repo). It is not a droplet z dataset. — [GitHub](https://github.com/xytmhy/DID-ANet-Defocus-Deblurring)
- General defocusing particle tracking (GDPT; Barnkob and Rossi, Exp. Fluids 2020): its synthetic datasets (generated with MicroSIG, about 20,000 particles per parameter set, varying SNR and density) are stated to be freely available at https://defocustracking.com/. I did not open the download page. — [arXiv 1912.01669](https://arxiv.org/pdf/1912.01669)
- DefocusTracker is an open-source MATLAB toolbox for defocus-based single-camera 3D particle tracking (JORS 9:22, 2021, doi 10.5334/jors.351). — [arXiv 2102.03056](https://arxiv.org/pdf/2102.03056)

### Inferences
- GDPT's calibration-stack approach is the closest classical analogue to our pipeline and a good non-deep baseline: match the image against a reference stack recorded at known z. DefocusTracker could be run on our focus-knob stacks for comparison.
- The droplet literature confirms the standard recipe: synthetic pretraining plus a small real calibration set, with an optical asymmetry used to get the sign. For us, the brightfield sphere's bright or dark central spot flip across focus may provide that asymmetry. This is an inference and should be verified on our own stacks.

### Gaps
- No public real backlit droplet or bubble dataset with ground-truth z was found.
- The defocustracking.com dataset page, file formats and license were not opened.
- The Physics of Fluids 2022 paper's data availability was not checked.
