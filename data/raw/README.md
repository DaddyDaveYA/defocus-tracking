# Raw sweeps

Not tracked in git (~900 MB). Originals are the zips one level above this repo:
`Lab/Sphere_1.zip ... Lab/Sphere_7.zip`.

To rebuild the processed dataset, unzip them so the layout is
`data/raw/<anything>/<Sphere_N>/z_minus_N.tiff` (build_dataset.py globs `<root>/*/*/`), then:

    python research/tools/qc.py data/raw qc.json Sphere_8
    python research/tools/build_dataset.py data/raw qc.json <out_dir> Sphere_8

Naming the sessions matters: data/raw also holds test frames and annotated images that qc.py would otherwise try to read.

Each sweep folder holds `z_minus_N.tiff`, `z_zero.tiff`, `z_plus_N.tiff`
(FLIR Blackfly 2448x2048 via SpinView; Sphere_1/2/3/7 raw Bayer, Sphere_4/5/6 Mono8).
