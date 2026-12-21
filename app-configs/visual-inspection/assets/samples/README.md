# Sample pictures

Each folder here is a use case of the inspection page: its `.jpg`, `.jpeg` and `.png` files are the samples the
page offers, and its `usecase.json` holds the words the page uses. See
[Add Your Own Use Case](../../README.md#add-your-own-use-case) for the keys and for adding a folder of your own.

The samples only give meaningful results with a model trained on the matching pictures.

- `tray/`: 18 computer-drawn pictures of a made-up procedure-kit tray, made by `tools/make_tray_images.py`, which
  also makes the matching training and test pictures.
- `cells/`: 16 microscope photos of single red blood cells, taken by `tools/make_cell_images.py` from the malaria
  single-cell image set of the Lister Hill National Center for Biomedical Communications, U.S. National Library of
  Medicine ([data sheet](https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html)).
  Each one is the source picture centred on a square and resized, with the black around the cell painted in
  the cell's own colour. The set is described in Rajaraman S,
  Antani SK, Poostchi M, Silamut K, Hossain MA, Maude RJ, Jaeger S, Thoma GR: Pre-trained convolutional neural
  networks as feature extractors toward improved malaria parasite detection in thin blood smear images.
  [PeerJ 6:e4568, 2018](https://doi.org/10.7717/peerj.4568). They are here for a workshop example, not for
  diagnosis.

  Courtesy of the National Library of Medicine. The data sheet states no licence for these pictures, and this
  repository's [MIT licence](../../../../LICENSE) does not cover them.
