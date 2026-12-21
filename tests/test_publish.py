"""Offline tests for scripts/publish.py: no network, no tokens needed.

    pip install pytest requests huggingface_hub
    python -m pytest -q tests/
"""
from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import publish  # noqa: E402

TABLES = {
    "data/customers.csv": "customer_id\nC1\nC2\n",
    "data/accounts.csv": "account_id\nA1\nA2\nA3\n",
    "data/transactions.csv": "transaction_id\nT1\nT2\nT3\nT4\n",
    "answer_key/transaction_labels.csv": "transaction_id,is_illicit\nT1,true\nT2,false\nT3,false\nT4,false\n",
    "answer_key/cases.csv": "case_id\nCS1\n",
}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A copy of the repo with fake sector zips, so tests never touch the real files."""
    root = tmp_path / "repo"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "staging", "dist", "__pycache__"))
    monkeypatch.setattr(publish, "ROOT", root)
    monkeypatch.setattr(publish, "RELEASE", root / "release.json")
    monkeypatch.delenv("RELEASE_TAG", raising=False)
    dist = tmp_path / "dist"
    dist.mkdir()
    for sector in ("fintech", "credit_union"):
        with zipfile.ZipFile(dist / f"aletheon-aml-package-v1-{sector}.zip", "w") as zf:
            for name, body in TABLES.items():
                zf.writestr(f"aletheon-aml-package-v1-{sector}/{name}", body)
    staging = tmp_path / "staging"
    publish.stage(dist, staging)
    return root, staging


def test_stage_counts_rows(repo):
    _, staging = repo
    stats = json.loads((staging / "stats.json").read_text())
    assert stats["fintech"] == {"zip": "aletheon-aml-package-v1-fintech.zip", "customers": 2, "accounts": 3,
                                "transactions": 4, "illicit_transactions": 1, "cases": 1}
    assert (staging / "packages" / "credit_union" / "data" / "transactions.csv").exists()


def test_tag_must_match_version(repo, monkeypatch):
    monkeypatch.setenv("RELEASE_TAG", "v9.9.9")
    with pytest.raises(SystemExit):
        publish.load_release()


def test_templates_have_no_unknown_fields(repo):
    root, staging = repo
    publish.render(staging)
    vals = publish.values(publish.load_release(), staging)
    for tpl in ("hf/README.md", "kaggle/description.md"):
        assert "{{" not in publish.render_text((root / tpl).read_text(), vals)
    assert "{{" not in (root / "README.md").read_text()
    assert "cc-by-4.0" in (root / "hf" / "README.md").read_text()


def test_skips_without_tokens(repo, monkeypatch, capsys):
    _, staging = repo
    for var in ("ZENODO_TOKEN", "ZENODO_SANDBOX_TOKEN", "HF_TOKEN", "KAGGLE_KEY", "KAGGLE_API_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    publish.zenodo(staging)
    publish.hf(staging)
    publish.kaggle(staging)
    out = capsys.readouterr().out
    assert out.count("skipping") == 3


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload, self.status_code = payload, status
        self.content = b"x"
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


def test_zenodo_first_release_then_new_version(repo, monkeypatch):
    root, staging = repo
    monkeypatch.setenv("ZENODO_SANDBOX_TOKEN", "t")
    calls = []
    published = []

    def fake_request(self, method, url, **kw):
        calls.append((method, url))
        if method == "GET" and url.endswith("/deposit/depositions"):
            return FakeResponse(published)
        if method == "POST" and url.endswith("/deposit/depositions"):
            return FakeResponse({"id": 1, "links": {"bucket": "https://b/1"}, "files": []})
        if method == "POST" and url.endswith("/actions/newversion"):
            return FakeResponse({"links": {"latest_draft": "https://sandbox.zenodo.org/api/deposit/depositions/2"}})
        if method == "GET" and url.endswith("/depositions/2"):  # latest_draft link
            return FakeResponse({"id": 2, "links": {"bucket": "https://b/2"}, "files": [{"id": "old"}]})
        if method == "POST" and url.endswith("/actions/publish"):
            n = url.split("/")[-3]
            return FakeResponse({"doi": f"10.5072/zenodo.{n}", "conceptdoi": "10.5072/zenodo.0",
                                 "links": {"html": f"https://sandbox.zenodo.org/records/{n}"}})
        return FakeResponse({})

    with mock.patch("requests.Session.request", fake_request):
        publish.zenodo(staging)
        rel = json.loads((root / "release.json").read_text())
        assert ("PUT", "https://b/1/aletheon-aml-package-v1-fintech.zip") in calls
        # sandbox DOIs do not resolve, so they are never written into the public files
        assert rel["doi"] == "" and "10.5072" not in (root / "README.md").read_text()

        # live Zenodo: a new version of the existing record, and its DOI is recorded
        rel["zenodo"]["sandbox"] = False
        (root / "release.json").write_text(json.dumps(rel))
        monkeypatch.setenv("ZENODO_TOKEN", "t")
        published.append({"id": 1, "submitted": True, "title": rel["title"]})
        calls.clear()
        publish.zenodo(staging)
        assert ("POST", "https://zenodo.org/api/deposit/depositions/1/actions/newversion") in calls
        assert ("DELETE", "https://zenodo.org/api/deposit/depositions/2/files/old") in calls
        assert json.loads((root / "release.json").read_text())["doi"] == "10.5072/zenodo.2"
        assert "10.5072/zenodo.0" in (root / "README.md").read_text()


def test_hf_upload(repo, monkeypatch):
    _, staging = repo
    monkeypatch.setenv("HF_TOKEN", "t")
    with mock.patch("huggingface_hub.HfApi") as api_cls:
        publish.hf(staging)
    api = api_cls.return_value
    api.create_repo.assert_called_once()
    kw = api.upload_folder.call_args.kwargs
    folder = Path(kw["folder_path"])
    assert (folder / "README.md").read_text().startswith("---\nlicense: cc-by-4.0")
    assert (folder / "fintech" / "data" / "transactions.csv").exists()
    api.create_tag.assert_called_once()


def test_kaggle_create_when_missing(repo, monkeypatch):
    _, staging = repo
    monkeypatch.setenv("KAGGLE_KEY", "k")
    runs, created = [], {}

    def fake_run(cmd, **kw):
        runs.append(cmd)
        if cmd[2] == "create":
            created.update(json.loads((staging / "kaggle" / "dataset-metadata.json").read_text()))
        if cmd[2] == "status":
            return mock.Mock(returncode=1, stdout="404 not found", stderr="")
        if cmd[2] == "metadata" and "--update" not in cmd:
            (Path(cmd[-1]) / "dataset-metadata.json").write_text(json.dumps({"licenses": [{"name": "CC-BY-4.0-kaggle"}]}))
        return mock.Mock(returncode=0, stdout="Upload successful", stderr="")

    monkeypatch.setattr(publish.subprocess, "run", fake_run)
    publish.kaggle(staging)
    assert runs[1][:3] == ["kaggle", "datasets", "create"] and "--public" in runs[1]
    assert runs[3][:3] == ["kaggle", "datasets", "metadata"] and "--update" in runs[3]
    meta = json.loads((staging / "kaggle" / "dataset-metadata.json").read_text())
    assert meta["licenses"] == [{"name": "CC-BY-4.0-kaggle"}]  # Kaggle's own entry, sent back
    assert created["licenses"] == [{"name": "CC-BY-4.0"}]


def test_clean_secrets_strips_pasted_whitespace(monkeypatch):
    monkeypatch.setenv("ZENODO_SANDBOX_TOKEN", "  abc123\n")
    monkeypatch.setenv("HF_TOKEN", "\n")
    publish.clean_secrets()
    assert publish.os.environ["ZENODO_SANDBOX_TOKEN"] == "abc123"
    assert "HF_TOKEN" not in publish.os.environ


def test_kaggle_new_style_token_goes_to_api_token(repo, monkeypatch):
    _, staging = repo
    monkeypatch.setenv("KAGGLE_USERNAME", "someone")
    monkeypatch.setenv("KAGGLE_KEY", "KGAT_notalegacykey")
    monkeypatch.setenv("KAGGLE_API_TOKEN", "")  # so monkeypatch restores it afterwards
    seen = {}

    def fake_run(cmd, **kw):
        seen.setdefault("token", publish.os.environ.get("KAGGLE_API_TOKEN"))
        seen.setdefault("key", publish.os.environ.get("KAGGLE_KEY"))
        return mock.Mock(returncode=1 if cmd[2] == "status" else 0, stdout="", stderr="")
    monkeypatch.setattr(publish.subprocess, "run", fake_run)
    publish.kaggle(staging)
    assert seen == {"token": "KGAT_notalegacykey", "key": None}


def test_kaggle_error_with_exit_zero_fails(repo, monkeypatch):
    _, staging = repo
    monkeypatch.setenv("KAGGLE_KEY", "0" * 32)

    def fake_run(cmd, **kw):
        if cmd[2] == "status":
            return mock.Mock(returncode=1, stdout="", stderr="")
        return mock.Mock(returncode=0, stdout="Dataset creation error: You have exceeded the max category limit",
                         stderr="")
    monkeypatch.setattr(publish.subprocess, "run", fake_run)
    with pytest.raises(SystemExit, match="Kaggle upload failed"):
        publish.kaggle(staging)
