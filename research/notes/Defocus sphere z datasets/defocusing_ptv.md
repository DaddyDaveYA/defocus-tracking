# Defocusing particle tracking (DPT / GDPT / APTV / DPTV) and their public datasets

Context: the target use is a model that predicts a sphere's z, including the sign (above or below focus), from one brightfield image. Setup: Zeiss Axiovert 200, 10x objective, FLIR Blackfly 2448x2048 color camera, transmitted light, spheres of about 100 µm (some magnetic) in a thin water layer, and z set with the focus knob in 5–15 µm steps over about ±200 µm.

Verification legend: **[verified]** means I read the page or paper text myself. **[listed, not downloaded]** means the link appears on an official page but I did not download or open the file. **[unverified]** means it came from search snippets or a secondary source only.

## Q1. What datasets did GDPT, DefocusTracker, APTV and DPTV publish (links, particle size, imaging mode, magnification, z range/step, image counts, license)?

### Takeaway
The main public source is defocustracking.com (Barnkob & Rossi). It offers five ZIP datasets under CC BY-NC-SA 3.0. Three are synthetic MicroSIG sets that simulate 2 µm bright (fluorescence-like) particles at 10x, NA 0.3, over about 85–86 µm depth. The other two are small experimental work-through examples. KIT (Dreisbach et al.) published a 4.2 GB annotated DPTV dataset for neural-network particle detection under CC BY 4.0. None of these resembles 100 µm spheres in brightfield over ±200 µm. They are useful for testing and borrowing methods, not as training data for this setup.

### Cited Findings
**defocustracking.com Datasets page [verified page; files listed, not downloaded]** — [Datasets](https://defocustracking.com/datasets/)
- All five datasets are direct ZIP downloads hosted on defocustracking.com. The page mentions no Zenodo or Mendeley mirror. The license is Creative Commons Attribution-NonCommercial-ShareAlike 3.0. Dataset IDs follow the pattern XX-KKKNN-YY. — [Datasets](https://defocustracking.com/datasets/)
  - `JP-EXF01-20` (synthetic): "Datasets used in Barnkob and Rossi, Exp Fluids (2020)". https://defocustracking.com/Datasets/JP-EXF01-20.zip — [Datasets](https://defocustracking.com/datasets/)
  - `DT-WTE01-20` (synthetic): Work-Through Example 1 for DefocusTracker, similar to Dataset II. https://defocustracking.com/Datasets/DT-WTE01-20.zip — [Datasets](https://defocustracking.com/datasets/)
  - `DT-WTE02-20` (experimental): Work-Through Example 2. https://defocustracking.com/Datasets/DT-WTE02-20.zip — [Datasets](https://defocustracking.com/datasets/)
  - `DT-WTE03-20` (experimental): Work-Through Example 3. https://defocustracking.com/Datasets/DT-WTE03-20.zip — [Datasets](https://defocustracking.com/datasets/)
  - `JP-MST01-21` (synthetic): the challenge dataset from Barnkob et al., MST 2021. The page says the full datasets require contacting the authors. https://defocustracking.com/Datasets/JP-MST01-21.zip — [Datasets](https://defocustracking.com/datasets/)
- The Datasets page itself does not give particle size, imaging mode, magnification, z range, image counts, or whether ground truth is included. Those details come from the papers below. — [Datasets](https://defocustracking.com/datasets/)

**JP-EXF01-20: Barnkob & Rossi, "General Defocusing Particle Tracking: fundamentals and uncertainty assessment", Exp. Fluids 61 (2020) [verified, read via arXiv text]**
- All images are synthetic, made with MicroSIG (a ray-tracing generator with a simplified spherical lens model). Shared settings: bright, monodisperse particles with dp = 2 µm, M = 10x, NA = 0.3, f = 350 µm, 6.5 µm pixels, background I0 = 500 counts, measurement depth h = 86 µm. — [arXiv 1912.01669](https://arxiv.org/abs/1912.01669); [ar5iv HTML](https://ar5iv.labs.arxiv.org/html/1912.01669)
- **Dataset I** has 3 × 60 images with 361 particles each, on a loose 19 × 19 grid (no overlap), at 3 noise levels. **Dataset II** has 12 subsets of about 20,000 particles each, with source density NS from 0.05 (1200 images) to 0.59 (100 images). **Dataset III** has 10 subsets of 34 images with 600 particles each, plus a linear intensity gradient. The calibration stacks are 3 × 12 stacks with Ncal values including 15, 20, 50, 200 and 500. — [ar5iv 1912.01669](https://ar5iv.labs.arxiv.org/html/1912.01669)
- MicroSIG is open source at gitlab.com/defocustracking. — [ar5iv 1912.01669](https://ar5iv.labs.arxiv.org/html/1912.01669)
- The images are 1024 × 1024 pixels, 16-bit grayscale (Dataset II as used in Rossi & Barnkob MST 2021). — [arXiv 1912.01912](https://arxiv.org/abs/1912.01912v3)

**JP-MST01-21: Barnkob, Cierpka, Chen, Sachs, Mäder & Rossi, "Defocus particle tracking: a comparison of methods based on model functions, cross-correlation, and neural networks", Meas. Sci. Technol. 32, 094011 (2021), DOI 10.1088/1361-6501/abfef6 [verified, read via the Bologna repository PDF]** — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- **Synthetic:** MicroSIG images of 2 µm particles, 10x objective with spherical aberration, h = 85 µm. The set covers 3 astigmatism levels (none, mild, strong) × 3 noise levels × 7 particle densities, giving 63 datasets of about 20,000 particle images each. Images are up to 1200 particles in 1024 × 1024 pixels (NS of about 0.6). Background is 500 counts and particle signal is 700–1400 counts. — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- **Challenge:** the paper proposes an "open quantitative challenge" on the mild-astigmatism, high-noise dataset. The goal is the highest measured particle density at the lowest uncertainty. Download is through defocustracking.com. — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- **Experimental calibration:** fluorescent PS particles of 2.5 µm sedimented in a sealed chamber. Zeiss Axio Observer 7 with a Plan-Neofluar 20x/0.4 objective, a cylindrical lens (fc = 250 mm, about 40 mm in front of the camera), 532 nm laser, LaVision sCMOS camera. The stage scanned xy in 70 µm steps (121 positions) and z over 80 µm in 1 µm steps. That gives 9,801 frames with about 35 particles each. z = 0 is set at the lowest scanned position, and z comes from the motorized stage read-out. It is unclear whether this experimental set is inside JP-MST01-21, because the datasets page says full data must be requested. — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf); [Datasets](https://defocustracking.com/datasets/)
- **Neural networks:** VGG16 and VGG19 depth regressors (also tested: EfficientNet-B0, NASNet-mobile) trained on 17,328 noise-free, non-overlapping synthetic particle images. The final regressors used 51,984 images. Faster R-CNN was used for detection. The NN methods "generally showed the lowest performance" compared with model-function and cross-correlation methods. The authors note that experimental calibrations typically give only "few hundreds discrete depth positions", which is too few labeled data for NNs. — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)

**DT-WTE02-20 (evaporating droplet, experimental) [verified from the paper that uses the same experiment; not confirmed to be identical to the ZIP]**
- This is the experiment in Rossi & Barnkob, MST 32 (2021): a 2 mm water droplet with 1 µm polystyrene spheres, imaged with inverted epi-fluorescence from below. Images are 1280 × 1080, 16-bit. Calibration used sedimented particles scanned in 2 µm steps over 100 µm (Ncal = 51), with a 1.33 refractive-index factor for scanning in air and measuring in water. — [ar5iv 1912.01912](https://ar5iv.labs.arxiv.org/html/1912.01912)
- The DefocusTracker paper describes WTE2 as the 3D flow inside an evaporating droplet. — [ar5iv 2102.03056](https://ar5iv.labs.arxiv.org/html/2102.03056)
- WTE3 contents: **unknown**. It is not described in the JORS paper or on the DefocusTracker page. — [DefocusTracker page](https://defocustracking.com/defocustracker/)

**Original GDPT, Barnkob, Kähler & Rossi, Lab Chip 15 (2015) [unverified; from search snippets only]**
- GDPT was demonstrated on 2 µm spheres. Reported uncertainty was about 0.1 µm in-plane and 2 µm in depth, over a 1510 × 1270 × 160 µm³ volume. — [RSC author version](https://pubs.rsc.org/en/content/getauthorversionpdf/C5LC00562K) (snippet only)

**KIT DPTV neural-network dataset (Dreisbach et al., MST 2022, DOI 10.1088/1361-6501/ac8a09) [record page verified]**
- RADAR4KIT dataset, DOI 10.35097/1333 (also KITopen 10.5445/IR/1000146837), 4.2 GB, CC BY 4.0, published 2023-06-21. It contains annotated DPTV images for training particle-detection NNs, unannotated particle images for image-to-image (realism) translation, and the trained networks. Example code is listed at GitHub MaxDreisbach/DPTV_ML_Particle_detection (repo **not opened**). — [RADAR record](https://radar.kit.edu/radar/en/dataset/OuMtuIbiNLsGIrYp)
- The record does not state particle size, imaging mode, magnification, image count, or whether depth labels exist. The task is detection, which suggests xy annotations, but that is not confirmed. — [RADAR record](https://radar.kit.edu/radar/en/dataset/OuMtuIbiNLsGIrYp)
- A follow-up paper (Sax, Dreisbach, Leister, Kriegseis, MST 2023) combines NN detection with conventional localization. — [IOP](https://iopscience.iop.org/article/10.1088/1361-6501/acd4b4) (search snippet)

**APTV**
- I found no public APTV calibration dataset in my searches. Brockmann & Hussong (Exp Fluids 2021) study APTV calibration in suspensions up to 19.9% volume fraction. They report σz/Δz = 0.90% in dilute and 2.53% in semi-dilute suspensions. I found no data release for this work. — [arXiv 2010.11843](https://arxiv.org/pdf/2010.11843)

### Inferences
- Every public GDPT/DefocusTracker benchmark found so far uses small (1–2.5 µm), bright (fluorescent or darkfield-like) tracers over 80–100 µm depth with 1–2 µm z steps. That is a different optical regime from 100 µm spheres in transmitted light. A 100 µm sphere is close to or larger than the 10x depth of field, refracts light like a lens, and casts a dark or bright edge and halo rather than a ring PSF. These datasets are best for pipeline validation, such as checking an NCC calibration-matching implementation, not as training data.
- The MST 2021 challenge shows the community's metric convention: σz/h against recall and measured particle density. The same convention could be reused to report results on our own data.
- The NC (non-commercial) license on defocustracking.com data is fine for academic research. Derivatives must be ShareAlike.

### Gaps
- I did not download the ZIPs, so file sizes, exact file lists, ground-truth formats, and whether calibration stacks are included separately in each ZIP are unverified.
- WTE3 contents are unknown.
- KIT dataset imaging details (particle size, brightfield or fluorescence, depth labels) are unknown. The GitHub repo was not opened.
- I did not search for or verify whether König et al. (MST 2020, cascaded CNN for APTV) released data.
- I did not verify any general "µPTV benchmark". The 4th International PIV Challenge, which had a micro case, is cited in the MST paper, but I did not check its data.

## Q2. Is there any work using brightfield or transmitted-light imaging of large (tens to hundreds of µm) particles, including ring or edge patterns used for depth?

### Takeaway
Yes. The closest match is Ball-Lens APTV (BLAPTV) by Brockmann, Kazerooni, Brandt & Hussong (Exp. Fluids 61:67, 2020). It uses transparent, non-fluorescent particles of about 124 µm under bright-field or backlight illumination. The particle's own lens focus spot, made astigmatic by a cylindrical lens, encodes z with an uncertainty of about 1.8% of the particle diameter. The GDPT algorithm is also stated to work on brightfield images. I found no public brightfield large-particle dataset.

### Cited Findings
- BLAPTV uses transparent, non-fluorescent particles under bright-field or backlight illumination. The particles act as ball lenses that focus light to a point, and that point's astigmatic shape encodes the out-of-plane position. Reported position uncertainty is about 1.8% of the particle diameter for 124 µm particles. The paper studies how particle diameter and particle/liquid refractive-index mismatch change the calibration curves. It was validated in laminar channel flow. — [TUprints record](https://tuprints.ulb.tu-darmstadt.de/23900); [Springer](https://link.springer.com/article/10.1007/s00348-020-2900-5) (both from search summaries; I could not read the full PDF because of bot protection and a paywall redirect)
- The same source compares against earlier backlight work with 110 µm opaque particles, which had a depth error of about 127% of the particle diameter. This suggests that opaque (for example magnetic) spheres give much weaker depth information than transparent ones. — [TUprints PDF](https://tuprints.ulb.tu-darmstadt.de/23900/1/s00348-020-2900-5.pdf) (search summary only, **unverified detail**)
- Rossi & Barnkob state the fast GDPT algorithm works on darkfield and brightfield images. Their synthetic "brightfield" images are simply intensity-inverted darkfield images, and with the refinement step they found no significant difference between image types. — [ar5iv 1912.01912](https://ar5iv.labs.arxiv.org/html/1912.01912)
- Classic defocusing methods (from Willert & Gharib 1992) were developed for particles of roughly 10 µm to 1 mm. — [Cornell biofluidics PDF](https://biofluidics.bee.cornell.edu/assets/ef05.pdf) (search snippet, **unverified**)
- Franchini et al. (Adv. Water Resources 2019) used standard brightfield illumination with a CMOS camera and machine-learning calibration of generalized-Gaussian fit parameters. They report a 7 µm out-of-plane error over a 240 µm slice. Particle size was not confirmed. — [Imperial Spiral](https://spiral.imperial.ac.uk/entities/publication/5e8bab4e-0f63-4945-b76a-cc237fb8ff5b) (search snippet)
- Afik (arXiv 1310.1371) detects diffraction rings of out-of-focus fluorescent particles for real-time 3D tracking at 70 Hz, with a detection rate above 94%. This is ring-radius-to-depth, but in fluorescence. — [arXiv 1310.1371](https://arxiv.org/pdf/1310.1371) (search snippet)
- In the MST 2021 comparison, Gaussian model-function methods degrade on ring-shaped images, while NCC handles them robustly. — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)

### Inferences
- For our transparent spheres, the ball-lens focal spot (a bright point or caustic above or below the sphere's equator) is a strong, sign-sensitive cue. BLAPTV is the most relevant prior art to read in full. For opaque magnetic spheres, depth must come from edge blur and the diffraction halo, which the 110 µm opaque comparison suggests is much weaker.
- The color camera adds little for brightfield z unless there is chromatic aberration. Chromatic focal shift could in principle act as an extra sign cue, but I found no source testing this.

### Gaps
- I could not read the full BLAPTV paper: magnification, z range and step, cylindrical lens details, and the data availability statement are not verified.
- I found no public dataset of brightfield images of 50–150 µm spheres at known z.

## Q3. How do these methods resolve the above/below-focus sign ambiguity, and what are the lessons for us?

### Takeaway
There are three approaches. (1) Rely on natural asymmetry from spherical aberration: below focus gives sharp rings, above focus gives a blurred Gaussian-like spot. (2) Deliberately add astigmatism with a cylindrical lens, so the ellipse orientation flips across focus. (3) Put the whole measurement volume on one side of focus, so a calibration stack with known z direction never sees the ambiguity. Barnkob et al. recommend mild astigmatism even for NCC methods, because errors otherwise peak near focus.

### Cited Findings
- Astigmatism via cylindrical lenses was introduced to "break the axis symmetry of the optical system" and produce elliptical images whose length and width encode depth (Kao & Verkman 1994, and APTV). — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- Conclusion of MST 2021: astigmatism is required only for model-function methods, but "it is advisable to introduce a mild astigmatism for all methods" to lower uncertainty near focus. Strong astigmatism adds aberrations and raises uncertainty. Without astigmatism, cross-correlation shows "large uncertainties only in the focal region". — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- In GDPT benchmarks, spherical aberration makes images sharp and ring-shaped below focus (low z) and blurred and Gaussian-like above focus (high z). Uncertainty rises above z/h ≈ 0.6, where images are harder to tell apart. — [ar5iv 1912.01669](https://ar5iv.labs.arxiv.org/html/1912.01669)
- The GDPT and DefocusTracker papers I read do not explicitly discuss sign ambiguity. They define z relative to the calibration stack (for example, z = 0 at the lowest scanned position) and use the motorized stage read-out. — [ar5iv 1912.01669](https://ar5iv.labs.arxiv.org/html/1912.01669); [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- Calibration in air versus measurement in water needs a refractive-index correction (factor 1.33 in Rossi & Barnkob). Field curvature was the dominant systematic error and was mapped and corrected. — [ar5iv 1912.01912](https://ar5iv.labs.arxiv.org/html/1912.01912)

### Inferences
- Lessons for our ±200 µm brightfield setup:
  - (a) Check empirically whether our images are asymmetric through focus. A thick objective/coverslip/water path plus the sphere's own lensing usually makes them so, for example a bright central spot on one side and a dark core on the other.
  - (b) If the sign is ambiguous near focus, a weak cylindrical lens in the camera path (APTV style) is the community's standard fix.
  - (c) Or offset the focus so all spheres sit on one side.
  - (d) Focus-knob z is a nominal stage displacement. With spheres in water, the apparent and actual focal shifts differ by roughly the refractive-index ratio. Label data as stage z, or correct it consistently.
  - (e) Map field curvature by calibrating at several xy positions, as done in MST 2021 with 121 positions.
- Our 5–15 µm step over ±200 µm gives about 27–80 calibration planes. That is comparable to the Ncal = 50 that GDPT found adequate, with sub-image parabolic interpolation recovering sub-step accuracy. This is an inference from the GDPT Ncal study and must be re-checked for large particles.

### Gaps
- I found no paper that explicitly quantifies above/below confusion rates for GDPT without astigmatism.

## Q4. Can their calibration-based approaches (reference z-stack plus image similarity) be used directly with our data, and is software available (Python/MATLAB)?

### Takeaway
In principle, yes. GDPT is a model-free method: it normalized-cross-correlates target images against an experimental calibration stack of a reference particle at known z. That is exactly a focus-knob z-stack of one of our spheres. DefocusTracker (MATLAB, MIT license, GitLab) implements this. Its Python version was still listed as under development. The method is simple enough to reimplement in Python with OpenCV or scikit-image NCC.

### Cited Findings
- GDPT needs a calibration stack: images of a reference particle at known z, "for instance using a motorized focusing stage". Depth is the z of the best-matching calibration image under normalized cross-correlation, with peak Cm in [0, 1]. — [ar5iv 1912.01669](https://ar5iv.labs.arxiv.org/html/1912.01669); [ar5iv 2102.03056](https://ar5iv.labs.arxiv.org/html/2102.03056)
- The fast algorithm works as follows. NCC of a calibration subset against the full frame gives candidate peaks (threshold about 0.5). The Cm profile across the subset is matched to expected profiles, giving a discrete z with resolution h/Ncal. An optional refinement step blanks detected particles to handle overlap. A three-point parabolic sub-image interpolation then gives continuous z. — [ar5iv 1912.01912](https://ar5iv.labs.arxiv.org/html/1912.01912)
- GDPT's advantage is that it "can be applied even using minor quality optical systems without knowledge of the transfer function". — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf)
- DefocusTracker: MATLAB (R2018a+; needs the Image Processing, Curve Fitting and Statistics toolboxes), MIT license, hosted on GitLab, Journal of Open Research Software 9(1):22 (2021). The paper says a Python version is in preparation. — [ar5iv 2102.03056](https://ar5iv.labs.arxiv.org/html/2102.03056); [search summary of JORS PDF](https://cris.unibo.it/retrieve/handle/11585/918576/0892b9f2-26ea-44ae-82bd-efa0130f719b/2021-Barnkob-JORS-DefocusTracker.pdf)
- defocustracking.com lists DefocusTracker v2.0.0 (MATLAB) as the latest stable release, with a zip from GitLab. Python is "under development" on the develop branch. Work-through examples are WTE0 (I/O basics, with data in the repo), WTE1 (synthetic 3D localization) and WTE2 (evaporating droplet). There is also a support forum. — [DefocusTracker page](https://defocustracking.com/defocustracker/); [Home](https://defocustracking.com/)
- MicroSIG, the synthetic image generator (ray tracing, spherical lens model, astigmatism option), is open source on gitlab.com/defocustracking. — [ar5iv 1912.01669](https://ar5iv.labs.arxiv.org/html/1912.01669)
- The NN approach needs large labeled sets. Strategies to "virtually increase the number of training data" exist (König et al. 2020; Dreisbach et al. 2022 realism transfer of synthetic images). — [Unibo PDF](https://cris.unibo.it/bitstream/11585/918481/3/2021-Barnkob-MST-comparison-pp.pdf); [RADAR record](https://radar.kit.edu/radar/en/dataset/OuMtuIbiNLsGIrYp)

### Inferences
- **Direct usability:** our focus-knob stack of one sphere is a GDPT calibration stack. NCC matching against it is a strong, training-free baseline for our ML model, and it is easy to reproduce in Python. Caveats:
  - Brightfield images have a non-zero, possibly uneven background, so subtract or flat-field it first. The GDPT papers tested only intensity gradients and inverted images.
  - Our spheres are large (about 100 µm, roughly 100+ pixels across at 10x, depending on pixel size and adapter), so templates will be large. Downsampling may be needed.
  - Sphere-to-sphere variation (size, magnetic versus non-magnetic, opaque versus transparent) breaks the "identical particle" assumption. Use separate stacks per particle type, or several reference particles.
  - The color camera should be converted to one channel, or channels used separately. Debayering matters.
- MicroSIG is designed around small point-like tracers and a simplified lens model. Whether it can simulate 100 µm refracting or opaque spheres is unverified and doubtful. Wave-optics or Mie / ray-tracing of a thick sphere would likely be needed for synthetic pretraining.
- The MST 2021 finding that NNs underperformed NCC was for small tracers with synthetic training data. It is a cautionary data point for our plan, but not decisive for large-particle brightfield images.

### Gaps
- I did not inspect the GitLab repository file list, so the current state of the Python port is unverified beyond the website's "under development" note.
- I did not verify whether DefocusTracker has been applied by others to brightfield images of large particles (the forum and gallery were not searched).
