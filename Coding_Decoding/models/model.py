import math

import torch
from torch import nn
from torch.nn import functional as F

from .resnet_vit import Resnet_ViT_Decoder_DC, Resnet_ViT_Encoder_DC


class Semantic_Encoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = Resnet_ViT_Encoder_DC(128, 256)

    def forward(self, inputs, snr):
        return self.encoder(inputs, snr)


class Semantic_Decoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.decoder = Resnet_ViT_Decoder_DC(128, 256)

    def forward(self, inputs, snr):
        return self.decoder(inputs, snr)


class Semantic_Communication_Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.semantic_encoder = Semantic_Encoder()
        self.semantic_decoder = Semantic_Decoder()

    @staticmethod
    def normalize(inputs):
        return F.normalize(inputs, p=2, dim=1) * math.sqrt(inputs.shape[1])

    def transmit_with_permute(self, inputs, snr, cr, permute_pattern):
        features = self.semantic_encoder(inputs, snr)[:, :cr * 4, :]
        feature_shape = features.shape
        flattened = features.reshape(features.shape[0], -1)
        normalized = self.normalize(flattened)
        mask = torch.ones_like(normalized)
        mean_power = torch.sum(torch.square(torch.abs(normalized)), dim=1) / torch.clamp(
            torch.sum(mask, dim=1), min=1e-8
        )
        threshold = 2 * torch.sqrt(mean_power)
        magnitude = torch.abs(normalized)
        difference = F.relu(magnitude - threshold.unsqueeze(1))
        scale = 1 - difference / (magnitude + 1e-8)
        permuted = (scale * normalized)[:, permute_pattern]
        half_length = permuted.shape[1] // 2
        symbols = torch.complex(permuted[:, :half_length], permuted[:, half_length:])
        return symbols, feature_shape

    def receive_with_permute(self, symbols, snr, cr, feature_shape, inverse_pattern):
        features = torch.cat([symbols.real, symbols.imag], dim=1)[:, inverse_pattern]
        features = self.normalize(features).reshape(feature_shape)
        features = F.pad(features, (0, 0, 0, 0, 0, 256 - cr * 4, 0, 0))
        return self.semantic_decoder(features, snr)

    @staticmethod
    def construct_permute_book(length, group_size, seed=42):
        generator = torch.Generator(device="cpu").manual_seed(seed)
        permutations = []
        inverses = []
        for index in range(group_size):
            permutation = torch.randperm(length, generator=generator)
            inverse = torch.empty_like(permutation)
            inverse[permutation] = torch.arange(length)
            permutations.append(permutation)
            inverses.append(inverse)
        return permutations, inverses
