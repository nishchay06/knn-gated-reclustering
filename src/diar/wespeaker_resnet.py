# This file contains code from the WeSpeaker toolkit
# (https://github.com/wenet-e2e/wespeaker, commit
# 9fecd6cb4f47475d01761d87c826298dff4ef18c), files wespeaker/models/resnet.py
# and wespeaker/models/pooling_layers.py, with this notice:
#
# Copyright (c) 2021 Shuai Wang (wsstriving@gmail.com)
#               2022 Zhengyang Chen (chenzhengyang117@gmail.com)
#               2023 Bing Han (hanbing97@sjtu.edu.cn)
#               2024 Zhengyang Chen (chenzhengyang117@gmail.com)
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# Changes: the authors of this repository kept only the ResNet34 model, the
# statistics pooling layer and the feature extraction, and put them into one
# file. See THIRD_PARTY_NOTICES.md.

"""The WeSpeaker ResNet34 speaker encoder (E6 of the v3 experiments).

The model is ``Wespeaker/wespeaker-voxceleb-resnet34-LM`` on Hugging Face
(CC BY 4.0, not gated): a ResNet34 r-vector with 256 dimensions, trained on
VoxCeleb2 dev with large-margin fine-tuning (Wang et al. 2023,
arXiv:2210.17016). Its file ``avg_model`` is a PyTorch state dict.

This module is a copy of the architecture of the WeSpeaker toolkit
(https://github.com/wenet-e2e/wespeaker, Apache-2.0,
``wespeaker/models/resnet.py`` and ``pooling_layers.py`` at commit
9fecd6cb4f47475d01761d87c826298dff4ef18c): ResNet34 with 32 base channels,
80 filter banks, statistics pooling (mean and standard deviation, "TSTP")
and one linear embedding layer. The names of the layers are the same as in
the toolkit, so the state dict loads without changes. The toolkit package
itself needs many other packages (s3prl, whisper, peft and more), so the
run does not install it.

The features are those of ``wespeaker.cli.speaker.Speaker``: Kaldi filter
banks (``torchaudio.compliance.kaldi.fbank``: 80 bins, 25 ms frames, 10 ms
shift, Hamming window, no dither) of the waveform in 16-bit integer scale,
and the mean of each segment is subtracted (CMN).

This module needs torch. ``diar.embed.WeSpeakerEmbedder`` imports it only
when it loads the model.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

N_MELS = 80
FRAME_LENGTH_MS = 25
FRAME_SHIFT_MS = 10


class BasicBlock(nn.Module):
    expansion = 1

    def __init__(self, in_planes, planes, stride=1):
        super().__init__()
        self.conv1 = nn.Conv2d(in_planes, planes, kernel_size=3, stride=stride, padding=1,
                               bias=False)
        self.bn1 = nn.BatchNorm2d(planes)
        self.conv2 = nn.Conv2d(planes, planes, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(planes)
        self.shortcut = nn.Sequential()
        if stride != 1 or in_planes != planes:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_planes, planes, kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(planes))

    def forward(self, x):
        out = F.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out = out + self.shortcut(x)
        return F.relu(out)


class ResNet34(nn.Module):
    """ResNet34 of WeSpeaker: input (batch, frames, 80), output (batch, 256)."""

    def __init__(self, feat_dim=N_MELS, embed_dim=256, m_channels=32,
                 num_blocks=(3, 4, 6, 3)):
        super().__init__()
        self.in_planes = m_channels
        self.stats_dim = int(feat_dim / 8) * m_channels * 8
        self.conv1 = nn.Conv2d(1, m_channels, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(m_channels)
        self.layer1 = self._make_layer(m_channels, num_blocks[0], 1)
        self.layer2 = self._make_layer(m_channels * 2, num_blocks[1], 2)
        self.layer3 = self._make_layer(m_channels * 4, num_blocks[2], 2)
        self.layer4 = self._make_layer(m_channels * 8, num_blocks[3], 2)
        self.seg_1 = nn.Linear(self.stats_dim * 2, embed_dim)

    def _make_layer(self, planes, n, stride):
        layers = []
        for s in [stride] + [1] * (n - 1):
            layers.append(BasicBlock(self.in_planes, planes, s))
            self.in_planes = planes
        return nn.Sequential(*layers)

    def forward(self, x):
        x = x.permute(0, 2, 1).unsqueeze(1)            # (B, T, F) -> (B, 1, F, T)
        out = F.relu(self.bn1(self.conv1(x)))
        out = self.layer4(self.layer3(self.layer2(self.layer1(out))))
        mean = out.mean(dim=-1).flatten(start_dim=1)   # statistics pooling (TSTP)
        std = torch.sqrt(torch.var(out, dim=-1) + 1e-7).flatten(start_dim=1)
        return self.seg_1(torch.cat((mean, std), 1))


def load_resnet34(path, device="cpu"):
    """The model with the weights of ``avg_model`` (the ArcMargin projection is not used)."""
    state = torch.load(path, map_location="cpu", weights_only=True)
    state = {k: v for k, v in state.items() if not k.startswith("projection.")}
    model = ResNet34()
    model.load_state_dict(state, strict=True)
    return model.to(device).eval()


def fbank(wav, sample_rate=16000):
    """Kaldi filter banks (frames, 80) of a float waveform tensor in [-1, 1] (1-D)."""
    import torchaudio.compliance.kaldi as kaldi

    return kaldi.fbank((wav * (1 << 15)).unsqueeze(0), num_mel_bins=N_MELS,
                       frame_length=FRAME_LENGTH_MS, frame_shift=FRAME_SHIFT_MS,
                       dither=0.0, sample_frequency=sample_rate, window_type="hamming")


def window_features(feats, n_windows, frames_per_window, frames_per_hop):
    """(n_windows, frames_per_window, 80) feature windows with CMN, from file features.

    Window i has the frames i * frames_per_hop to i * frames_per_hop +
    frames_per_window - 1. With Kaldi frames (no padding at the edges,
    ``snip_edges``), these frames are the same as the frames of the window
    audio alone, because each frame uses only its own 25 ms of audio.
    """
    w = feats.unfold(0, frames_per_window, frames_per_hop)[:n_windows]   # (n, 80, frames)
    w = w.permute(0, 2, 1)
    return w - w.mean(dim=1, keepdim=True)
