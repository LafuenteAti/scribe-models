#!/usr/bin/env python3
"""Valida manifest.json con las mismas reglas que la app Scribe.

Uso:
    python tools/validate_manifest.py                 # solo el formato
    python tools/validate_manifest.py --check-urls    # además comprueba que
                                                      # cada URL responde y su tamaño

Sale con código 1 si hay errores (la GitHub Action falla y no se publica
un manifiesto roto sin que te enteres).
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

SUPPORTED_SCHEMA = 1
KNOWN_CATEGORIES = {"whisper", "segmentation", "embedding", "vad"}
RESERVED = {"state.json", "catalog_cache.json"}
FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SHA_RE = re.compile(r"^[a-f0-9]{64}$")
REQUIRED = {"id": str, "category": str, "name": str, "version": str,
            "url": str, "fileName": str, "sizeBytes": int, "sha256": str}


def validate(data):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["la raíz debe ser un objeto"], warnings
    if data.get("schemaVersion") != SUPPORTED_SCHEMA:
        errors.append(f"schemaVersion debe ser {SUPPORTED_SCHEMA}")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(data.get("updatedAt", ""))):
        warnings.append("updatedAt debería ser una fecha AAAA-MM-DD")

    cats = data.get("categories", [])
    cat_ids = set()
    for i, c in enumerate(cats):
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) \
                or not isinstance(c.get("title"), str):
            errors.append(f"categoría {i + 1}: necesita 'id' y 'title'")
            continue
        if c["id"] in cat_ids:
            errors.append(f"categoría '{c['id']}' repetida")
        cat_ids.add(c["id"])
        if c["id"] not in KNOWN_CATEGORIES:
            warnings.append(f"categoría '{c['id']}': la app actual no la sabe usar")

    models = data.get("models")
    if not isinstance(models, list) or not models:
        errors.append("'models' debe ser una lista no vacía")
        return errors, warnings

    ids, files = set(), set()
    for i, m in enumerate(models):
        tag = f"modelo {i + 1}"
        if not isinstance(m, dict):
            errors.append(f"{tag}: debe ser un objeto")
            continue
        tag = m.get("id", tag)
        for k, t in REQUIRED.items():
            if not isinstance(m.get(k), t) or isinstance(m.get(k), bool):
                errors.append(f"{tag}: falta '{k}' o no es {t.__name__}")
        if any(e.startswith(f"{tag}:") for e in errors):
            continue
        if not m["url"].startswith("https://"):
            errors.append(f"{tag}: la URL debe empezar por https://")
        fn = m["fileName"]
        if not FILE_RE.match(fn) or ".." in fn or fn.endswith(".part") or fn in RESERVED:
            errors.append(f"{tag}: fileName no válido")
        if m["sizeBytes"] <= 0:
            errors.append(f"{tag}: sizeBytes debe ser > 0")
        if not SHA_RE.match(m["sha256"]):
            errors.append(f"{tag}: sha256 debe ser 64 caracteres hex en minúscula")
        if m["id"] in ids:
            errors.append(f"{tag}: id repetido")
        if fn in files:
            errors.append(f"{tag}: fileName repetido")
        ids.add(m["id"])
        files.add(fn)
        if m["category"] not in KNOWN_CATEGORIES:
            warnings.append(f"{tag}: categoría '{m['category']}' no soportada; "
                            "la app actual lo ocultará")
        elif cat_ids and m["category"] not in cat_ids:
            warnings.append(f"{tag}: su categoría no está en 'categories'")
    return errors, warnings


def check_url(m):
    req = urllib.request.Request(m["url"], method="HEAD",
                                 headers={"User-Agent": "scribe-models-validator"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            size = r.headers.get("Content-Length")
            if size is not None and int(size) != m["sizeBytes"]:
                return f"{m['id']}: el servidor dice {size} bytes, el manifiesto {m['sizeBytes']}"
    except Exception as e:  # noqa: BLE001
        return f"{m['id']}: la URL no responde ({e})"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest", nargs="?", default="manifest.json")
    ap.add_argument("--check-urls", action="store_true")
    args = ap.parse_args()

    try:
        data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {args.manifest} no es JSON válido: {e}")
        return 1
    errors, warnings = validate(data)
    if args.check_urls and not errors:
        errors += [e for e in (check_url(m) for m in data["models"]) if e]
    for w in warnings:
        print(f"AVISO: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors:
        return 1
    print(f"OK: {len(data['models'])} modelos válidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
