from __future__ import annotations

import hashlib
import mimetypes
import os
import re
import shutil
from pathlib import Path
from typing import Optional

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.urls import reverse

from .models import FileAsset, FileAuditEvent, FileVersion


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def safe_filename(name: str, max_stem: int = 70) -> str:
    p = Path(name)
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", p.stem)
    stem = re.sub(r"\s+", " ", stem).strip(" ._") or "file"
    return f"{stem[:max_stem]}{p.suffix.lower()}"


def version_root(asset: FileAsset) -> Path:
    root = Path(getattr(settings, "MEDIA_ROOT", Path(settings.BASE_DIR) / "media"))
    folder = root / "sls_file_versions" / str(asset.pk)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _metadata(path: Path) -> dict:
    return {
        "original_name": path.name,
        "extension": path.suffix.lower(),
        "mime_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        "size": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def audit(asset, action, *, user=None, version=None, request=None, **details):
    ip = None
    if request is not None:
        ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
    return FileAuditEvent.objects.create(
        asset=asset,
        version=version,
        action=action,
        user=user if getattr(user, "is_authenticated", False) else None,
        ip_address=ip or None,
        details=details,
    )


def ensure_asset_for_path(path, *, title="", source_label="", category="", user=None) -> FileAsset:
    path = Path(path).resolve()
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(str(path))
    metadata = _metadata(path)
    asset = FileAsset.objects.filter(current_path=str(path)).first()
    created = False
    if asset is None:
        asset = FileAsset.objects.create(
            title=title or path.stem,
            current_path=str(path),
            source_label=source_label,
            category=category,
            created_by=user if getattr(user, "is_authenticated", False) else None,
            **metadata,
        )
        created = True
    else:
        changed = False
        for key, value in metadata.items():
            if getattr(asset, key) != value:
                setattr(asset, key, value)
                changed = True
        if title and asset.title != title:
            asset.title = title
            changed = True
        if source_label and asset.source_label != source_label:
            asset.source_label = source_label
            changed = True
        if changed:
            asset.save()
    capture_version(asset, path, user=user, reason="Первинна реєстрація" if created else "Оновлення файла")
    return asset


def ensure_asset_for_instance(instance, field_name="file", *, user=None, reason="Збереження файла") -> Optional[FileAsset]:
    file_obj = getattr(instance, field_name, None)
    if not file_obj:
        return None
    try:
        path = Path(file_obj.path).resolve()
    except Exception:
        return None
    if not path.exists():
        return None
    content_type = ContentType.objects.get_for_model(instance, for_concrete_model=False)
    asset, _ = FileAsset.objects.get_or_create(
        content_type=content_type,
        object_id=instance.pk,
        field_name=field_name,
        defaults={
            "title": getattr(instance, "title", "") or path.stem,
            "current_path": str(path),
            "source_label": str(instance),
            "created_by": user if getattr(user, "is_authenticated", False) else None,
        },
    )
    asset.title = getattr(instance, "title", "") or asset.title or path.stem
    asset.current_path = str(path)
    asset.source_label = str(instance)
    metadata = _metadata(path)
    for key, value in metadata.items():
        setattr(asset, key, value)
    asset.save()
    capture_version(asset, path, user=user, reason=reason)
    return asset


@transaction.atomic
def capture_version(asset: FileAsset, source_path, *, user=None, reason="") -> FileVersion:
    source = Path(source_path).resolve()
    if not source.exists() or not source.is_file():
        raise FileNotFoundError(str(source))
    metadata = _metadata(source)
    latest = asset.versions.order_by("-version_number").first()
    if latest and latest.sha256 == metadata["sha256"]:
        if not latest.is_current:
            asset.versions.update(is_current=False)
            latest.is_current = True
            latest.save(update_fields=["is_current"])
        return latest

    number = (latest.version_number if latest else 0) + 1
    filename = f"v{number:04d}_{safe_filename(source.name)}"
    target = version_root(asset) / filename
    shutil.copy2(source, target)
    asset.versions.update(is_current=False)
    version = FileVersion.objects.create(
        asset=asset,
        version_number=number,
        stored_path=str(target),
        source_path=str(source),
        reason=reason,
        created_by=user if getattr(user, "is_authenticated", False) else None,
        is_current=True,
        **metadata,
    )
    asset.current_path = str(source)
    for key, value in metadata.items():
        setattr(asset, key, value)
    asset.save()
    audit(asset, "create" if number == 1 else "version", user=user, version=version, reason=reason)
    return version


@transaction.atomic
def restore_version(version: FileVersion, *, user=None) -> FileVersion:
    asset = version.asset
    source = Path(version.stored_path)
    destination = Path(asset.current_path)
    if not source.exists():
        raise FileNotFoundError(str(source))
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    new_version = capture_version(asset, destination, user=user, reason=f"Відновлено з v{version.version_number}")
    audit(asset, "restore", user=user, version=new_version, restored_from=version.version_number)
    return new_version


def asset_for_instance(instance, field_name="file") -> Optional[FileAsset]:
    if not instance or not getattr(instance, "pk", None):
        return None
    ct = ContentType.objects.get_for_model(instance, for_concrete_model=False)
    return FileAsset.objects.filter(content_type=ct, object_id=instance.pk, field_name=field_name).first()


def viewer_url(asset: FileAsset, version: Optional[FileVersion] = None, return_url="") -> str:
    url = reverse("sls_file_platform:view", kwargs={"asset_id": asset.pk})
    params = []
    if version:
        params.append(f"version={version.version_number}")
    if return_url:
        from urllib.parse import urlencode
        params.append(urlencode({"return_url": return_url}))
    return url + ("?" + "&".join(params) if params else "")
