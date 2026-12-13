"""Local Sentence-BERT inference. Run this file once to fetch the pinned model."""

import hashlib
from functools import lru_cache
from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIRECTORY = Path(__file__).parent / ".models" / REVISION
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
}


def verified(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == digest


def prepare():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        path = DIRECTORY / Path(name).name
        if not verified(path, digest):
            tmp = path.with_suffix(".part")
            url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
            with urlopen(url, timeout=120) as response, tmp.open("wb") as out:
                copyfileobj(response, out)
            if not verified(tmp, digest):
                raise ValueError(f"Checksum mismatch for {name}")
            tmp.replace(path)
        print(f"Verified {name}")


class MiniLM:
    def __init__(self):
        for name, digest in FILES.items():
            if not verified(DIRECTORY / Path(name).name, digest):
                raise OSError("Missing or invalid MiniLM model")
        self.tokenizer = Tokenizer.from_file(str(DIRECTORY / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=256)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(DIRECTORY / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )

        # Per model instance, only public catalog text is cached.
        self.destination = lru_cache(maxsize=64)(self.encode)

    def encode(self, text):
        tokens = self.tokenizer.encode(text)
        inputs = {
            "input_ids": np.array([tokens.ids], dtype=np.int64),
            "attention_mask": np.array([tokens.attention_mask], dtype=np.int64),
            "token_type_ids": np.array([tokens.type_ids], dtype=np.int64),
        }
        # One unpadded sequence per call, so every token contributes to mean pooling.
        hidden = self.session.run(["last_hidden_state"], inputs)[0]
        vector = hidden[0].mean(axis=0)
        return vector / np.linalg.norm(vector)


if __name__ == "__main__":
    prepare()
