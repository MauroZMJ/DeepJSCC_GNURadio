import torch

from common import DEFAULT_CHECKPOINT, resolve_path
from models.model import Semantic_Communication_Model


def model_define(model_type="resnet_vit_dc", checkpoint=DEFAULT_CHECKPOINT):
    if model_type != "resnet_vit_dc":
        raise ValueError("Only resnet_vit_dc is supported.")
    checkpoint = resolve_path(checkpoint)
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint}. Use --checkpoint PATH.")
    saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if not isinstance(saved, dict) or "model_state_dict" not in saved:
        raise ValueError("Checkpoint must contain model_state_dict.")
    unused = {
        f"{module}.{layer}.{parameter}"
        for module, layers in (
            ("channel_encoder", ("linear1", "linear2")),
            ("channel_decoder", ("linear1", "linear2", "linear3")),
        )
        for layer in layers
        for parameter in ("weight", "bias")
    }
    state = {name: value for name, value in saved["model_state_dict"].items() if name not in unused}
    model = Semantic_Communication_Model()
    model.load_state_dict(state, strict=True)
    return model.eval()
