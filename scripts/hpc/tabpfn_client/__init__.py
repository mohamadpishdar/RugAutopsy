"""Local stand-in for `tabpfn_client` that runs the open TabPFN checkpoint instead of the API.

The analysis scripts call `tabpfn_client.TabPFNClassifier(model_path="v2.5_real", ...)`. With this
folder first on PYTHONPATH (scripts/hpc/run_all.sh does that), the same calls run the open
checkpoint tabpfn-v2.5-classifier-v2.5_real.ckpt from Hugging Face on a local GPU (or CPU),
so no API key or quota is needed. Set TABPFN_MODEL_PATH to the downloaded .ckpt file.
"""
import os

from tabpfn import TabPFNClassifier as _LocalTabPFN

__all__ = ["TabPFNClassifier", "set_access_token"]
__version__ = "local-checkpoint"


def set_access_token(_token):
    """The API token is not needed locally."""


class TabPFNClassifier(_LocalTabPFN):
    def __init__(self, model_path="v2.5_real", random_state=0, **kwargs):
        ckpt = os.environ.get("TABPFN_MODEL_PATH")
        if not ckpt or not os.path.exists(ckpt):
            raise RuntimeError("Set TABPFN_MODEL_PATH to the tabpfn-v2.5-classifier-v2.5_real.ckpt file")
        kwargs.setdefault("device", os.environ.get("TABPFN_DEVICE", "auto"))
        super().__init__(model_path=ckpt, random_state=random_state, **kwargs)
