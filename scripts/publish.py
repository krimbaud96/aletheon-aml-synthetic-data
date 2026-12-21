#!/usr/bin/env python3
"""Publish an Aletheon data release to Zenodo, Hugging Face and Kaggle.

Run by .github/workflows/publish.yml when a GitHub Release is published. Each
step can also be run by hand:

    python scripts/publish.py stage   dist/ staging/   # unzip packages, count rows
    python scripts/publish.py zenodo  staging/         # new DOI version (env ZENODO_TOKEN)
    python scripts/publish.py hf      staging/         # upload dataset   (env HF_TOKEN)
    python scripts/publish.py kaggle  staging/         # new version      (env KAGGLE_USERNAME, KAGGLE_KEY)
    python scripts/publish.py render  staging/         # fill README.md and CITATION.cff only

All listing text comes from release.json, so every platform says the same thing.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE = ROOT / "release.json"


def load_release() -> dict:
    rel = json.loads(RELEASE.read_text(encoding="utf-8"))
    tag = os.environ.get("RELEASE_TAG", "").lstrip("v")
    if tag and tag != rel["version"]:
        sys.exit(f"release tag v{tag} does not match release.json version {rel['version']}; "
                 "bump the version in release.json first")
    return rel


def save_release(rel: dict) -> None:
    RELEASE.write_text(json.dumps(rel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def count_rows(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


# ---------------------------------------------------------------- stage

def stage(zips_dir: Path, out: Path) -> None:
    """Unzip each sector package into out/packages/<sector>/ and record row counts."""
    rel = load_release()
    if out.exists():
        shutil.rmtree(out)
    (out / "packages").mkdir(parents=True)
    (out / "zips").mkdir()
    stats = {}
    for sector, cfg in rel["sectors"].items():
        found = sorted(zips_dir.glob(f"*{cfg['zip_suffix']}"))
        if len(found) != 1:
            sys.exit(f"expected one *{cfg['zip_suffix']} in {zips_dir}, found {len(found)}")
        zpath = found[0]
        shutil.copy(zpath, out / "zips" / zpath.name)
        dest = out / "packages" / sector
        with zipfile.ZipFile(zpath) as zf:
            for member in zf.infolist():
                parts = Path(member.filename).parts
                if not parts or member.is_dir() or ".." in parts:
                    continue
                rel_path = Path(*parts[1:]) if len(parts) > 1 else Path(parts[0])
                target = dest / rel_path
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        if not (dest / "data" / "transactions.csv").exists():
            sys.exit(f"{zpath.name} has no data/transactions.csv")
        labels = dest / "answer_key" / "transaction_labels.csv"
        with labels.open(newline="", encoding="utf-8") as fh:
            illicit = sum(1 for r in csv.DictReader(fh) if r["is_illicit"] == "true")
        stats[sector] = {
            "zip": zpath.name,
            "customers": count_rows(dest / "data" / "customers.csv"),
            "accounts": count_rows(dest / "data" / "accounts.csv"),
            "transactions": count_rows(dest / "data" / "transactions.csv"),
            "illicit_transactions": illicit,
            "cases": count_rows(dest / "answer_key" / "cases.csv"),
        }
    (out / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    for sector, s in stats.items():
        print(f"{sector}: {s['transactions']:,} transactions, {s['illicit_transactions']:,} illicit, {s['cases']} cases")


# ---------------------------------------------------------------- templates

def size_category(n: int) -> str:
    for lo, hi, label in [(0, 1e3, "n<1K"), (1e3, 1e4, "1K<n<10K"), (1e4, 1e5, "10K<n<100K"),
                          (1e5, 1e6, "100K<n<1M"), (1e6, 1e7, "1M<n<10M"), (1e7, 1e8, "10M<n<100M")]:
        if lo <= n < hi:
            return label
    return "n>1T"


def values(rel: dict, staging: Path) -> dict:
    stats = json.loads((staging / "stats.json").read_text(encoding="utf-8"))
    rows = []
    for sector, s in stats.items():
        share = 100 * s["illicit_transactions"] / s["transactions"]
        rows.append(f"| {rel['sectors'][sector]['name']} | `{sector}/` | {s['customers']:,} | {s['accounts']:,} | "
                    f"{s['transactions']:,} | {share:.2f}% | {s['cases']:,} |")
    total = sum(s["transactions"] for s in stats.values())
    doi = rel.get("concept_doi") or rel.get("doi")
    zenodo_host = "sandbox.zenodo.org" if rel["zenodo"].get("sandbox") else "zenodo.org"
    return {
        "title": rel["title"], "short_title": rel["short_title"], "subtitle": rel["subtitle"],
        "version": rel["version"], "label": rel["label"], "credit": rel["credit"], "description": rel["description"],
        "github_repo": rel["github_repo"], "huggingface_repo": rel["huggingface_repo"],
        "kaggle_dataset": rel["kaggle_dataset"],
        "keywords_yaml": "\n".join(f"  - {k}" for k in rel["keywords"]),
        "size_category": size_category(total),
        "stats_table": "\n".join(rows),
        "year": str(dt.date.today().year), "date": dt.date.today().isoformat(),
        "doi": doi or "",
        "doi_badge": (f"[![DOI](https://{zenodo_host}/badge/DOI/{doi}.svg)](https://doi.org/{doi})" if doi else ""),
        "doi_line": (f"DOI: [{doi}](https://doi.org/{doi})" if doi else "DOI: assigned on first Zenodo publication"),
        "doi_cff": (f'doi: "{doi}"' if doi else "# doi: added automatically after the first Zenodo publication"),
        "zenodo_row": (f"| [Zenodo](https://doi.org/{doi}) | Permanent archive with a DOI, for citation |" if doi
                       else "| Zenodo | Permanent archive with a DOI, for citation (link appears after the first release) |"),
    }


def render_text(text: str, vals: dict) -> str:
    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key not in vals:
            sys.exit(f"unknown template field {{{{{key}}}}}")
        return vals[key]
    return re.sub(r"\{\{(\w+)\}\}", sub, text)


def render(staging: Path) -> None:
    """Fill the repo README.md and CITATION.cff from their templates."""
    rel = load_release()
    vals = values(rel, staging)
    for tpl, out in [("templates/README.md", "README.md"), ("templates/CITATION.cff", "CITATION.cff")]:
        (ROOT / out).write_text(render_text((ROOT / tpl).read_text(encoding="utf-8"), vals), encoding="utf-8")
        print(f"wrote {out}")


# ---------------------------------------------------------------- Zenodo

def zenodo(staging: Path) -> None:
    import requests

    rel = load_release()
    sandbox = rel["zenodo"].get("sandbox", True)
    token = os.environ.get("ZENODO_SANDBOX_TOKEN" if sandbox else "ZENODO_TOKEN")
    if not token:
        print(f"skipping Zenodo: {'ZENODO_SANDBOX_TOKEN' if sandbox else 'ZENODO_TOKEN'} is not set")
        return
    api = "https://sandbox.zenodo.org/api" if sandbox else "https://zenodo.org/api"
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"

    def call(method: str, url: str, **kw):
        r = s.request(method, url if url.startswith("http") else api + url, timeout=300, **kw)
        if r.status_code >= 400:
            sys.exit(f"Zenodo {method} {url} failed: {r.status_code} {r.text[:500]}")
        return r.json() if r.content else {}

    mine = call("GET", "/deposit/depositions", params={"size": 25, "sort": "mostrecent"})
    published = [d for d in mine if d.get("submitted") and d.get("title") == rel["title"]]
    if published:
        latest = max(published, key=lambda d: d["id"])
        print(f"new version of Zenodo record {latest['id']}")
        draft = call("GET", call("POST", f"/deposit/depositions/{latest['id']}/actions/newversion")["links"]["latest_draft"])
        for f in draft.get("files", []):
            call("DELETE", f"/deposit/depositions/{draft['id']}/files/{f['id']}")
    else:
        print("creating the first Zenodo record")
        draft = call("POST", "/deposit/depositions", json={})

    for z in sorted((staging / "zips").glob("*.zip")):
        with z.open("rb") as fh:
            call("PUT", f"{draft['links']['bucket']}/{z.name}", data=fh)
        print(f"  uploaded {z.name}")

    links = (f"<p>Source and documentation: <a href=\"https://github.com/{rel['github_repo']}\">GitHub</a> · "
             f"<a href=\"https://huggingface.co/datasets/{rel['huggingface_repo']}\">Hugging Face</a> · "
             f"<a href=\"https://www.kaggle.com/datasets/{rel['kaggle_dataset']}\">Kaggle</a></p>")
    metadata = {
        "upload_type": "dataset",
        "title": rel["title"],
        "publication_date": dt.date.today().isoformat(),
        "creators": rel["creators"],
        "description": f"<p><strong>{rel['label']}</strong></p><p>{rel['description']}</p>{links}",
        "access_right": "open",
        "license": "cc-by-4.0",
        "keywords": rel["keywords"],
        "version": rel["version"],
        "related_identifiers": [
            {"identifier": f"https://github.com/{rel['github_repo']}", "relation": "isSupplementedBy",
             "resource_type": "software"},
        ],
    }
    call("PUT", f"/deposit/depositions/{draft['id']}", json={"metadata": metadata})
    done = call("POST", f"/deposit/depositions/{draft['id']}/actions/publish")
    doi, concept = done.get("doi", ""), done.get("conceptdoi", "")
    print(f"published {done['links']['html']}  DOI {doi}  (all versions: {concept})")
    if sandbox:
        # Sandbox DOIs (10.5072/...) are test DOIs that doi.org does not resolve: keep them out of
        # the README, CITATION.cff and the Hugging Face and Kaggle cards.
        print("sandbox run: DOI not recorded. Set zenodo.sandbox to false in release.json for the real DOI.")
        return
    rel["doi"], rel["concept_doi"] = doi, concept
    save_release(rel)
    render(staging)


# ---------------------------------------------------------------- Hugging Face

def hf(staging: Path) -> None:
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("skipping Hugging Face: HF_TOKEN is not set")
        return
    from huggingface_hub import HfApi

    rel = load_release()
    up = staging / "hf"
    if up.exists():
        shutil.rmtree(up)
    shutil.copytree(staging / "packages", up)
    card = render_text((ROOT / "hf" / "README.md").read_text(encoding="utf-8"), values(rel, staging))
    (up / "README.md").write_text(card, encoding="utf-8")
    shutil.copy(ROOT / "LICENSE-DATA", up / "LICENSE")
    shutil.copy(ROOT / "notebooks" / "aletheon_aml_starter.ipynb", up / "aletheon_aml_starter.ipynb")

    api = HfApi(token=token)
    repo = rel["huggingface_repo"]
    api.create_repo(repo, repo_type="dataset", private=False, exist_ok=True)
    api.upload_folder(repo_id=repo, repo_type="dataset", folder_path=str(up),
                      commit_message=f"Release v{rel['version']}",
                      delete_patterns=[f"{s}/**" for s in rel["sectors"]])
    api.create_tag(repo, tag=f"v{rel['version']}", repo_type="dataset", exist_ok=True)
    print(f"published https://huggingface.co/datasets/{repo} (tag v{rel['version']})")


# ---------------------------------------------------------------- Kaggle

def kaggle(staging: Path) -> None:
    if not (os.environ.get("KAGGLE_KEY") or os.environ.get("KAGGLE_API_TOKEN")):
        print("skipping Kaggle: KAGGLE_USERNAME and KAGGLE_KEY are not set")
        return
    key = os.environ.get("KAGGLE_KEY", "")
    if key and not os.environ.get("KAGGLE_API_TOKEN") and not re.fullmatch(r"[0-9a-f]{32}", key):
        # Kaggle's "Generate New Token" now gives an API token, not a legacy 32-character key.
        # The CLI reads that kind of token only from KAGGLE_API_TOKEN.
        os.environ["KAGGLE_API_TOKEN"] = key
        os.environ.pop("KAGGLE_KEY")
    rel = load_release()
    up = staging / "kaggle"
    if up.exists():
        shutil.rmtree(up)
    shutil.copytree(staging / "packages", up)
    vals = values(rel, staging)
    meta = json.loads((ROOT / "kaggle" / "dataset-metadata.json").read_text(encoding="utf-8"))
    meta["title"], meta["subtitle"], meta["id"] = rel["short_title"], rel["subtitle"], rel["kaggle_dataset"]
    meta["description"] = render_text((ROOT / "kaggle" / "description.md").read_text(encoding="utf-8"), vals)
    if not 6 <= len(meta["title"]) <= 50 or not 20 <= len(meta["subtitle"]) <= 80:
        sys.exit("Kaggle needs a title of 6-50 characters and a subtitle of 20-80")
    (up / "dataset-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    slug = rel["kaggle_dataset"]
    exists = subprocess.run(["kaggle", "datasets", "status", slug], capture_output=True, text=True)
    if exists.returncode == 0 and "ready" in exists.stdout.lower():
        cmd = ["kaggle", "datasets", "version", "-p", str(up), "-r", "zip", "-m", f"Release v{rel['version']}"]
    else:
        cmd = ["kaggle", "datasets", "create", "-p", str(up), "-r", "zip", "--public"]
    print(" ".join(cmd), flush=True)
    # The Kaggle CLI can report a failed create or version and still exit 0, so read its output too.
    done = subprocess.run(cmd, capture_output=True, text=True)
    print(done.stdout + done.stderr)
    if done.returncode != 0 or re.search(r"\berror\b", done.stdout + done.stderr, re.I):
        sys.exit("Kaggle upload failed; see the output above")
    # The licence is set when the dataset is created. Kaggle's metadata-update call rejects
    # the "CC-BY-4.0" name that create accepts but needs exactly one licence, so send back
    # the licence entry Kaggle itself reports for the dataset (kaggle-cli issue 1264).
    current = staging / "kaggle-current"
    current.mkdir(exist_ok=True)
    subprocess.run(["kaggle", "datasets", "metadata", slug, "-p", str(current)], check=False)
    try:
        meta["licenses"] = json.loads((current / "dataset-metadata.json").read_text(encoding="utf-8"))["licenses"][:1]
        print(f"Kaggle reports the licence as {meta['licenses']}")
    except (OSError, ValueError, KeyError):
        print("could not read Kaggle's licence entry; leaving the dataset's metadata as it is")
        meta = None
    if meta:
        (up / "dataset-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        sys.stdout.flush()
        subprocess.run(["kaggle", "datasets", "metadata", slug, "-p", str(up), "--update"], check=False)
    print(f"published https://www.kaggle.com/datasets/{slug}")


SECRETS = ("ZENODO_TOKEN", "ZENODO_SANDBOX_TOKEN", "HF_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN")


def clean_secrets() -> None:
    """Drop stray spaces and newlines that come with a pasted secret; they break HTTP headers."""
    for name in SECRETS:
        value = os.environ.get(name)
        if value is None:
            continue
        if value.strip():
            os.environ[name] = value.strip()
        else:
            del os.environ[name]


def main(argv: list[str]) -> None:
    clean_secrets()
    if len(argv) < 2 or argv[0] not in {"stage", "zenodo", "hf", "kaggle", "render"}:
        sys.exit(__doc__)
    cmd, path = argv[0], Path(argv[1])
    if cmd == "stage":
        stage(path, Path(argv[2]))
    else:
        {"zenodo": zenodo, "hf": hf, "kaggle": kaggle, "render": render}[cmd](path)


if __name__ == "__main__":
    main(sys.argv[1:])
