
from __future__ import annotations

import json
import re
import uuid
from hashlib import sha256
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_ROOT = Path(__file__).parent / "tenants"
_DB_ROOT = Path(__file__).parent / "db"


def _tenant_dir(tenant_id: str) -> Path:
    return _ROOT / tenant_id


def _config_path(tenant_id: str) -> Path:
    return _tenant_dir(tenant_id) / "config.json"


def _kb_path(tenant_id: str) -> Path:
    return _tenant_dir(tenant_id) / "knowledge.txt"


def chroma_db_path() -> Path:
    return _DB_ROOT / "chroma_db"


def chroma_manifest_path(tenant_id: str) -> Path:
    return _tenant_dir(tenant_id) / "chroma_manifest.json"


def knowledge_hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate_tenant_id() -> str:
    """Return a URL-safe, 12-character unique ID."""
    return uuid.uuid4().hex[:12]


def slugify(text: str) -> str:
    """Convert arbitrary text into a lower-case, hyphen-separated slug."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:40] or "tenant"


def create_tenant(
    display_name: str,
    knowledge_text: str,
    *,
    extra_config: dict[str, Any] | None = None,
) -> str:
    """
    Persist a new tenant and return its unique ID.

    Parameters
    ----------
    display_name:   Human-readable name shown on the admin page.
    knowledge_text: Full text of the knowledge-base document.
    extra_config:   Optional dict of additional metadata to store.

    Returns
    -------
    tenant_id: 12-character hex string.
    """
    tenant_id = generate_tenant_id()
    tenant_dir = _tenant_dir(tenant_id)
    tenant_dir.mkdir(parents=True, exist_ok=True)

    config: dict[str, Any] = {
        "tenant_id": tenant_id,
        "display_name": display_name,
        "created_at": datetime.now(tz=timezone.utc).isoformat(),
        **(extra_config or {}),
    }
    _config_path(tenant_id).write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _kb_path(tenant_id).write_text(knowledge_text, encoding="utf-8")

    return tenant_id


def update_tenant(
    tenant_id: str,
    *,
    display_name: str | None = None,
    knowledge_text: str | None = None,
    extra_config: dict[str, Any] | None = None,
) -> None:
    """
    Update an existing tenant's config and/or knowledge base.
    Raises FileNotFoundError if the tenant doesn't exist.
    """
    if not tenant_exists(tenant_id):
        raise FileNotFoundError(f"Tenant '{tenant_id}' not found.")

    if display_name is not None or extra_config is not None:
        cfg = get_tenant_config(tenant_id)
        if display_name is not None:
            cfg["display_name"] = display_name
        cfg.setdefault("updated_at", "")
        cfg["updated_at"] = datetime.now(tz=timezone.utc).isoformat()
        cfg.update(extra_config or {})
        _config_path(tenant_id).write_text(
            json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    if knowledge_text is not None:
        _kb_path(tenant_id).write_text(knowledge_text, encoding="utf-8")


def delete_tenant(tenant_id: str) -> None:
    """
    Delete a tenant and all associated data.
    Raises FileNotFoundError if the tenant doesn't exist.
    """
    import shutil

    d = _tenant_dir(tenant_id)
    if not d.exists():
        raise FileNotFoundError(f"Tenant '{tenant_id}' not found.")
    shutil.rmtree(d)


def tenant_exists(tenant_id: str) -> bool:
    return _tenant_dir(tenant_id).is_dir()


def get_tenant_config(tenant_id: str) -> dict[str, Any]:
    """Return the config dict for a tenant. Raises FileNotFoundError if missing."""
    p = _config_path(tenant_id)
    if not p.exists():
        raise FileNotFoundError(f"Tenant '{tenant_id}' not found.")
    return json.loads(p.read_text(encoding="utf-8"))


def get_knowledge_base(tenant_id: str) -> str:
    """Return the raw knowledge-base text. Returns '' if the file is missing."""
    p = _kb_path(tenant_id)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def get_knowledge_base_hash(tenant_id: str) -> str:
    return knowledge_hash(get_knowledge_base(tenant_id))


def list_tenants() -> list[dict[str, Any]]:
    """
    Return a list of all tenant config dicts, sorted by creation date (newest first).
    """
    if not _ROOT.exists():
        return []
    results: list[dict[str, Any]] = []
    for child in _ROOT.iterdir():
        if child.is_dir():
            cfg_file = child / "config.json"
            if cfg_file.exists():
                try:
                    results.append(json.loads(cfg_file.read_text(encoding="utf-8")))
                except json.JSONDecodeError:
                    pass
    results.sort(key=lambda c: c.get("created_at", ""), reverse=True)
    return results
