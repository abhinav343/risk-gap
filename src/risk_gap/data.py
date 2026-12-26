import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
NAME = "49_Industry_Portfolios_daily_CSV.zip"
URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/" + NAME


def load() -> pd.DataFrame:
    """Daily value-weighted returns as fractions; missing values are NaN."""
    DATA.mkdir(exist_ok=True)
    f = DATA / NAME
    if not f.exists():
        urllib.request.urlretrieve(URL, f)
    raw = f.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    r = parse(text)
    (DATA / "version.json").write_text(json.dumps(
        {"md5": hashlib.md5(raw).hexdigest(), "header": text.splitlines()[0], "last_day": str(r.index[-1].date())}))
    return r


def parse(text: str) -> pd.DataFrame:
    """The first table in the file is the value-weighted one."""
    lines = text.splitlines()
    i = next(k for k, s in enumerate(lines) if s.startswith(",") and "Agric" in s)
    j = i + 1
    while j < len(lines) and lines[j][:8].isdigit():
        j += 1
    d = pd.read_csv(io.StringIO("\n".join(lines[i:j])), index_col=0, skipinitialspace=True)
    d.index = pd.to_datetime(d.index.astype(str), format="%Y%m%d")
    d.columns = [c.strip() for c in d.columns]
    d = d.astype(float)
    return d.where(d > -99) / 100


def cost(dates) -> np.ndarray:
    """One-way trading cost by date (docs/design.md)."""
    y = pd.DatetimeIndex(dates).year + (pd.DatetimeIndex(dates).dayofyear - 1) / 365.25
    falling = np.interp(y, [1976, 1991, 2000], [0.0110, 0.0050, 0.0025])
    return np.select([y < 1953, y < 1976, y < 2001], [0.0085, 0.0110, falling], 0.0005)
