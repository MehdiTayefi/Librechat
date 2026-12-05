import os
import shutil
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
VECTOR_DIMENSION = 384

MODEL_WEIGHTS_BYTES = 470_641_600
MODEL_FILES = {
    "config.json": "69137736cab8b8903a07fe8afaafdda25aac55415a12a55d1bffa9f581abf959",
    "model.safetensors": "1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "tokenizer_config.json": "a1d6bc8734a6f635dc158508bef000f8e2e5a759c7d92f984b2c86e5ff53425b",
    "special_tokens_map.json": "d05497f1da52c5e09554c0cd874037a083e1dc1b9cfd48034d1c717f1afc07a7",
    "modules.json": "c6e29747481e8b5dd2b58401966aeac910de39092f90cda9a704b1545f902b04",
    "sentence_bert_config.json": "948201d8329907aae938fa62f9ceeed53f5694dacc2b87b9f3b78b37ee986529",
    "1_Pooling/config.json": "987f7a67a38fa564c849bb5d277c52ab9088a84368fc0be31a354125aebb12a0",
    "sentencepiece.bpe.model": "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
}


def file_sha256(path):
    digest = sha256()
    with path.open("rb") as file:
        while block := file.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def download_verified_model_file(url, destination, expected_sha256, expected_size=None):
    headers = {
        "User-Agent": "LibreChat-Dataset/0.1",
        "Accept-Encoding": "identity",
        "Cache-Control": "no-cache",
    }
    errors = []
    destination.parent.mkdir(parents=True, exist_ok=True)

    for variant in ("?download=true", ""):
        print(f"Downloading {destination.name} (attempt {len(errors) + 1})…", flush=True)
        try:
            http_request = Request(url + variant, headers=headers)
            with TemporaryDirectory(dir=destination.parent) as staging_dir:
                temp = Path(staging_dir) / destination.name
                with urlopen(http_request, timeout=90) as response:
                    if response.status != 200 or response.headers.get("Content-Range"):
                        raise ValueError(f"Server returned a partial response (HTTP {response.status}).")
                    declared_size = response.headers.get("Content-Length")
                    with temp.open("wb") as output:
                        shutil.copyfileobj(response, output, length=1024 * 1024)

                actual_size = temp.stat().st_size
                if expected_size is not None and actual_size != expected_size:
                    raise ValueError(f"Incomplete or unexpected file: {actual_size:,} of {expected_size:,} bytes.")
                if declared_size is not None and actual_size != int(declared_size):
                    raise ValueError(f"Incomplete download: {actual_size:,} of {int(declared_size):,} bytes.")

                actual_sha256 = file_sha256(temp)
                if actual_sha256 != expected_sha256:
                    raise ValueError(f"SHA-256 mismatch ({actual_size:,} bytes): {actual_sha256}.")

                temp.replace(destination)
            return
        except (HTTPException, OSError, ValueError) as exc:
            errors.append(str(exc))

    raise ValueError(f"Could not verify {destination.name}. " + " | ".join(errors))


def download_model_files(folder):
    folder = Path(folder)
    for name, expected_sha256 in MODEL_FILES.items():
        destination = folder / name
        if destination.is_file() and file_sha256(destination) == expected_sha256:
            continue
        url = f"https://huggingface.co/{MODEL_NAME}/resolve/{MODEL_REVISION}/{name}"
        size = MODEL_WEIGHTS_BYTES if name == "model.safetensors" else None
        download_verified_model_file(url, destination, expected_sha256, expected_size=size)
    return folder


def load_embedding_model(model_dir: Path):
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")

    import torch
    from sentence_transformers import SentenceTransformer

    model_dir = download_model_files(model_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Embedding device: {device}", flush=True)
    return SentenceTransformer(
        str(model_dir),
        device=device,
        local_files_only=True,
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True},
    )
