"""Download a file completely or not at all."""
import time
import urllib.request
from pathlib import Path


def fetch(url: str, path: Path, tries: int = 5, wait: float = 5.0) -> None:
    """Retries passing server errors. The file only gets its name once it is complete."""
    part = path.with_name(path.name + ".part")
    for i in range(tries):
        try:
            urllib.request.urlretrieve(url, part)
            part.replace(path)
            return
        except OSError:  # covers HTTP errors, dropped connections and short downloads
            part.unlink(missing_ok=True)
            if i == tries - 1:
                raise
            time.sleep(wait * 2**i)
