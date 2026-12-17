r"""Describe each station's place with a SatCLIP location embedding.

Usage::

    uv run --with torch --with einops --with sympy python scripts/satclip_embeddings.py \\
        SATCLIP_REPO CHECKPOINT IN.csv OUT.csv

SatCLIP (Klemmer et al. 2025) is a location encoder trained to match a place's
coordinates with Sentinel-2 imagery of it. Given a latitude and longitude it returns
256 numbers that describe what the place looks like from space. Here they are tried
as extra values describing a station's cell, to see whether they help estimate the
offset of the temperature source away from stations (``embedding_offsets_test.py``).

- ``SATCLIP_REPO``: a clone of https://github.com/microsoft/satclip. Only its
  location encoder is used; the image encoder, PyTorch Lightning and the training
  code are not imported.
- ``CHECKPOINT``: a pretrained model from the Hugging Face Hub, for example
  ``microsoft/SatCLIP-ResNet50-L10``. ``L10`` describes broad patterns, ``L40`` finer
  ones. It is loaded with ``weights_only=True``, so no code stored in it runs.
- ``IN.csv``: any table with ``station``, ``lat`` and ``lon`` columns.

``OUT.csv`` holds ``station`` and ``emb_000`` to ``emb_255``. Neither the code nor
the models are dependencies of the package.
"""

from __future__ import annotations

import csv
import importlib
import sys
import types
from pathlib import Path

import numpy as np
import torch


def encoder(repo: Path, checkpoint: Path) -> torch.nn.Module:
    """Return SatCLIP's location encoder with the checkpoint's weights."""
    # The package's __init__ imports the training code (PyTorch Lightning, torchgeo).
    # Register the package without running it, so that only the encoder is loaded.
    package = types.ModuleType("satclip")
    package.__path__ = [str(repo / "satclip")]
    sys.modules["satclip"] = package
    location = importlib.import_module("satclip.location_encoder")

    ckpt = torch.load(checkpoint, map_location="cpu", weights_only=True)
    hp = ckpt["hyper_parameters"]
    posenc = location.get_positional_encoding(
        hp["le_type"],
        hp["legendre_polys"],
        hp["harmonics_calculation"],
        hp["min_radius"],
        hp["max_radius"],
        hp["frequency_num"],
    )
    nnet = location.get_neural_network(
        hp["pe_type"],
        posenc.embedding_dim,
        hp["embed_dim"],
        hp["capacity"],
        hp["num_hidden_layers"],
    )
    weights = {k[k.index("nnet") :]: v for k, v in ckpt["state_dict"].items() if "nnet" in k}
    model = location.LocationEncoder(posenc, nnet).double()
    model.load_state_dict(weights)
    model.eval()
    return model


def main(argv: list[str]) -> int:
    """Write the embeddings."""
    model = encoder(Path(argv[1]), Path(argv[2]))
    with Path(argv[3]).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    lonlat = torch.tensor([[float(r["lon"]), float(r["lat"])] for r in rows], dtype=torch.float64)
    with torch.no_grad():
        embeddings = np.concatenate(
            [model(lonlat[i : i + 512]).numpy() for i in range(0, len(rows), 512)]
        )
    with Path(argv[4]).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["station", *(f"emb_{k:03d}" for k in range(embeddings.shape[1]))])
        for row, values in zip(rows, embeddings, strict=True):
            writer.writerow([row["station"], *np.round(values, 6)])
    print(f"{len(rows)} stations, {embeddings.shape[1]} values each", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
