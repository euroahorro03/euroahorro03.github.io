"""Public OpenCesta releases only. No account, shopper data or store requests.

Deploy with selection.json and duckdb. collect("YYYY-MM-DD") returns cents or
None per public product URL. A cache directory selects strictly offline mode.
"""
import gzip
import hashlib
import io
import json
import tarfile
import tempfile
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import duckdb

SELECTION = Path(__file__).with_name("selection.json")
LIMIT = 16 * 1024 * 1024
# Partition key -> chain, source zone, output bucket.
PARTS = {key: ("mercadona", key, key) for key in ("mad1", "bcn1", "vlc1", "alc1")}
PARTS.update(dia=("dia", "es-default", "dia"), ahorramas=("ahorramas", "madrid", "mad1"))
IDENTITY = ("url", "display_name", "brand", "ean", "unit_size", "size_format", "reference_format")


def _fetch(url, limit):
    with urlopen(Request(url, headers={"User-Agent": "EuroAhorro/1.0"}), timeout=40) as response:
        data = response.read(limit + 1)
        if not response.url.startswith("https://") or len(data) > limit:
            raise ValueError("Invalid public response")
        return data


def _archive(day, cache, selection):
    tag = "prices-" + day
    url = f"https://github.com/ruvelro/opencesta/releases/download/{tag}/prices.tar.gz"
    pinned = selection["sha256"].get(day)
    if cache is not None:
        path = Path(cache) / (tag + ".tar.gz")
        if day == selection["baseline"] and not path.exists():
            path = Path(cache) / "prices.tar.gz"
        if not path.is_file():
            raise HTTPError(url, 404, "Archive absent from offline cache", {}, None)
        if not pinned or path.stat().st_size > LIMIT:
            raise ValueError("Unverified archive in offline cache")
        data = path.read_bytes()
        digest = pinned
    else:
        api = f"https://api.github.com/repos/ruvelro/opencesta/releases/tags/{tag}"
        release = json.loads(_fetch(api, 512_000))
        if release["tag_name"] != tag:
            raise ValueError("Unexpected release tag")
        assets = [a for a in release["assets"] if a["name"] == "prices.tar.gz"]
        if not assets:
            raise HTTPError(url, 404, "Missing prices.tar.gz", {}, None)
        asset, = assets
        if asset["browser_download_url"] != url or not str(asset.get("digest")).startswith("sha256:"):
            raise ValueError("Invalid OpenCesta release asset")
        digest = asset["digest"].removeprefix("sha256:")
        data = _fetch(url, LIMIT)
    if hashlib.sha256(data).hexdigest() != digest or (pinned and pinned != digest):
        raise ValueError("OpenCesta SHA-256 mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        raw = stream.read(4 * LIMIT + 1)
    if len(raw) > 4 * LIMIT:
        raise ValueError("Oversized tar archive")
    try:
        return tarfile.open(fileobj=io.BytesIO(raw), mode="r:")
    except tarfile.TarError as exc:
        raise ValueError("Invalid OpenCesta archive") from exc


def _price(row, ref, chain, zone, day):
    try:
        if (row["chain"], row["zone"], row["captured_at"]) != (chain, zone, day):
            return None
        if row["is_pack"] is not False or row["is_discounted"] is not False:
            return None
        # The exact label also fixes the size when the source has no numeric size.
        if any(row[k] != ref[k] for k in IDENTITY):
            return None
        ts = datetime.fromisoformat(row["captured_at_ts"].replace("Z", "+00:00"))
        if ts.tzinfo is None or ts.astimezone(timezone.utc).date().isoformat() != day:
            return None
        price = Decimal(str(row["unit_price"]))
        cents = price * 100
        if not 1 <= cents <= 999999 or cents != int(cents):
            return None
        fmt = row["reference_format"]
        if fmt is not None:
            factor = {"kg": 1000, "l": 1000, "dc": 12, "ud": 1}[fmt.lower()]
            per_unit = Decimal(str(row["reference_price"]))
            if abs(price * factor / ref["pack"] - per_unit) > Decimal("0.011"):
                return None
        elif row["reference_price"] is not None and Decimal(str(row["reference_price"])) != price:
            return None
        return int(cents)
    except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError):
        return None


def collect(day, cache=None):
    """Raise HTTPError 404 for an absent release, keep individual gaps as None."""
    if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("Expected YYYY-MM-DD")
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    result = {bucket: {} for _, _, bucket in PARTS.values()}
    with _archive(day, cache, selection) as archive, tempfile.TemporaryDirectory() as tmp, \
            duckdb.connect(config={"threads": 1, "memory_limit": "256MB"}) as db:
        # Only known local files can be read. Never unpack paths supplied by the release.
        paths = {part: str(Path(tmp) / (part + ".parquet")) for part in PARTS}
        db.execute("SET allowed_paths = ?", [list(paths.values())])
        db.execute("SET enable_external_access = false")
        db.execute("SET lock_configuration = true")
        for part, (chain, zone, bucket) in PARTS.items():
            refs = selection["parts"][part]
            prices = result[bucket]
            prices.update((ref["url"], None) for ref in refs.values())
            name = f"data/chain={chain}/zone={zone}/date={day}/prices.parquet"
            matches = [m for m in archive.getmembers() if m.name == name]
            if len(matches) != 1 or not matches[0].isfile() or not 0 < matches[0].size <= LIMIT:
                continue
            try:
                with archive.extractfile(matches[0]) as source:
                    Path(paths[part]).write_bytes(source.read())
                table = db.read_parquet(paths[part])
                fields, rows = table.columns, table.fetchall()
            except (tarfile.TarError, duckdb.Error):
                continue
            seen = set()
            for values in rows:
                row = dict(zip(fields, values))
                sku = row.get("sku")
                if not isinstance(sku, str) or sku not in refs:
                    continue
                ref = refs[sku]
                prices[ref["url"]] = None if sku in seen else _price(row, ref, chain, zone, day)
                seen.add(sku)
    return result
