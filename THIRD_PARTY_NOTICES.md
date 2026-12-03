# Third-party notices

This file lists the third-party code, models, tools and datasets that this
repository contains or downloads. The code of this repository has the MIT
licence (see `LICENSE`). The items below keep their own licences.

The authors checked the licences on 2026-12-03. An item with the mark
UNVERIFIED has no licence statement that the authors could find. Check it
before you use it.

## 1. Code in this repository

### WeSpeaker toolkit (Apache License 2.0)

`src/diar/wespeaker_resnet.py` contains code of the WeSpeaker toolkit:

- Upstream: <https://github.com/wenet-e2e/wespeaker>
- Commit: `9fecd6cb4f47475d01761d87c826298dff4ef18c`
- Files: `wespeaker/models/resnet.py` and `wespeaker/models/pooling_layers.py`
- Licence: Apache License 2.0
  (<http://www.apache.org/licenses/LICENSE-2.0>). The upstream repository has
  no `NOTICE` file at this commit.

The upstream files have this notice:

```
Copyright (c) 2021 Shuai Wang (wsstriving@gmail.com)
              2022 Zhengyang Chen (chenzhengyang117@gmail.com)
              2023 Bing Han (hanbing97@sjtu.edu.cn)
              2024 Zhengyang Chen (chenzhengyang117@gmail.com)

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

  http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

Changes: the authors of this repository kept only the ResNet34 model, the
statistics pooling layer and the feature extraction, and put them into one
file. The names of the layers are the same as in the toolkit, so the
pretrained state dict loads without changes. The file also has this notice at
the top. `kaggle/run_all.ipynb` contains a copy of the same file.

No other file of this repository contains third-party code.

## 2. Pretrained models (downloaded, not in this repository)

The notebook downloads the model files at run time. The repository does not
contain model weights.

| Model | Source | Pinned revision | Licence |
|---|---|---|---|
| WeSpeaker ResNet34-LM | Hugging Face `Wespeaker/wespeaker-voxceleb-resnet34-LM` | `f0c48c298fd835726c27956a5d617bad7115627e` | CC BY 4.0 (model card) |
| SpeechBrain ECAPA-TDNN | Hugging Face `speechbrain/spkrec-ecapa-voxceleb` | `0f99f2d0ebe89ac095bcc5903c4dd8f72b367286` | Apache-2.0 (model card) |
| Resemblyzer `VoiceEncoder` | PyPI package `Resemblyzer==0.1.4` (the weights are in the package) | 0.1.4 | Apache-2.0 (licence of the package and of <https://github.com/resemble-ai/Resemblyzer>). The weights file has no separate licence statement: UNVERIFIED for the weights. |

Attribution for CC BY 4.0: the WeSpeaker ResNet34-LM model is the work of the
WeSpeaker authors (H. Wang et al., "WeSpeaker: a research and production
oriented speaker embedding learning toolkit", ICASSP 2023). This repository
does not change the model.

## 3. Tools (downloaded or installed, not in this repository)

| Tool | Source | Version | Licence |
|---|---|---|---|
| dscore | <https://github.com/nryant/dscore> | commit `e02f949ac6592279300a2c33d03daf9e0c12fd27` | BSD-2-Clause, Copyright (c) 2018, Neville Ryant (the `LICENSE` file at this commit) |
| NIST `md-eval-22.pl` (in dscore) | part of the dscore repository | dscore commit above | The file has no licence statement. UNVERIFIED. |
| spectralcluster | PyPI, <https://github.com/wq2012/SpectralCluster> | 0.2.24 | Apache-2.0 |
| SpeechBrain | PyPI, <https://github.com/speechbrain/speechbrain> | 1.1.2 | Apache-2.0 |

The notebook downloads dscore at the pinned commit. pip installs the other
packages of `requirements.txt` with their own licences.

## 4. Datasets (downloaded, not redistributed)

The repository contains no audio and no reference annotations. The notebook
downloads the audio and the references at run time. The included results
(`kaggle/runs/`) contain only file IDs, scores, counts and system RTTM files
of a few QUICK-run files, not the audio or the reference annotations.

| Data | Source | Pinned revision | Licence |
|---|---|---|---|
| VoxConverse v0.3 references | <https://github.com/joonson/voxconverse> | `24bf60be297701cd7e4ef18550c6d390c1b87365` | CC BY 4.0 (the README of the repository; the copyright of the videos stays with their owners) |
| VoxConverse audio (Hugging Face copy) | `diarizers-community/voxconverse` | `3acfa1b45ca4b7419aee999d67d94c617f9c9d47` | CC BY 4.0 (dataset card) |
| AMI Meeting Corpus audio, headset mix (Hugging Face copy) | `diarizers-community/ami`, config `ihm` | `8cdaae2eaf968f3b000b6eb1204ab9b8db006ed0` | CC BY 4.0 (dataset card and <https://groups.inf.ed.ac.uk/ami/corpus/license.shtml>) |
| AMI references (BUT setup, `only_words` RTTMs and UEMs) | <https://github.com/BUTSpeechFIT/AMI-diarization-setup> | `2509d8933721023fab4def2618aabd5c28eb82e9` | Apache-2.0 (licence of the repository) |

Cite the datasets:

- J. S. Chung, J. Huh, A. Nagrani, T. Afouras, A. Zisserman. "Spot the
  conversation: speaker diarisation in the wild." Interspeech 2020
  (VoxConverse).
- J. Carletta et al. "The AMI meeting corpus: a pre-announcement." Machine
  Learning for Multimodal Interaction (MLMI), LNCS 3869, 2006.
- F. Landini, J. Profant, M. Diez, L. Burget. "Bayesian HMM clustering of
  x-vector sequences (VBx) in speaker diarization." Computer Speech and
  Language, 2022 (BUT AMI setup).
