"""Install pinned local MLX weights without loading any remote code."""
from pathlib import Path
import hashlib
import requests

repo = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
revision = "50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b"
folder = Path(__file__).resolve().parents[1] / ".venv/teacher/model"
folder.mkdir(parents=True, exist_ok=True)
metadata = requests.get(f"https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true",timeout=30)
metadata.raise_for_status()
for item in sorted(metadata.json()["siblings"], key=lambda f:f["size"]):
    name = item["rfilename"]
    if not name.endswith((".json", ".txt", ".jinja", ".safetensors")) or "/" in name:
        continue
    target = folder / name
    if target.exists() and target.stat().st_size == item["size"]:
        continue
    partial = target.with_suffix(target.suffix+".partial")
    with requests.get(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", stream=True, timeout=100) as response:
        if not response.ok:
            raise RuntimeError(f"Download failed for {name}: {response.status_code}")
        digest = hashlib.sha256()
        with partial.open("wb") as file:
            for chunk in response.iter_content(2**20):
                file.write(chunk)
                digest.update(chunk)
    if partial.stat().st_size != item["size"] or ("lfs" in item and digest.hexdigest()!=item["lfs"]["sha256"]):
        raise ValueError(f"File verification failed for {name}")
    partial.replace(target)
    print(name, item["size"], flush=True)
