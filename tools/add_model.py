#!/usr/bin/env python3
"""Calcula tamaño y sha256 de un modelo y muestra la entrada lista para
pegar en manifest.json (o la añade directamente con --write).

Ejemplos:
    python tools/add_model.py https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin \
        --id whisper-turbo-q5 --category whisper --name "Whisper Turbo (q5)" \
        --description "Casi como Large, más ligero." --license MIT
    python tools/add_model.py URL --file ruta/local/al/modelo.bin ...   # sin volver a descargar
    ... --write                                                        # lo añade a manifest.json

Descarga el archivo entero (para modelos grandes tarda): el sha256 tiene que
ser el del archivo exacto que bajará la app.
"""
import argparse
import datetime
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def hash_stream(stream, total=None):
    h, size = hashlib.sha256(), 0
    while True:
        chunk = stream.read(1 << 20)
        if not chunk:
            break
        h.update(chunk)
        size += len(chunk)
        if total:
            print(f"\r  {size * 100 // total:3d} %", end="", file=sys.stderr)
    print("", file=sys.stderr)
    return size, h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--id", required=True)
    ap.add_argument("--category", required=True,
                    help="whisper | segmentation | embedding | vad")
    ap.add_argument("--name", required=True)
    ap.add_argument("--description", default="")
    ap.add_argument("--file-name", help="nombre en el móvil (por defecto, el de la URL)")
    ap.add_argument("--version", default="1")
    ap.add_argument("--license")
    ap.add_argument("--license-url")
    ap.add_argument("--recommended", action="store_true")
    ap.add_argument("--file", help="archivo ya descargado (no vuelve a descargar)")
    ap.add_argument("--write", action="store_true", help="añadir a manifest.json")
    args = ap.parse_args()

    if not args.url.startswith("https://"):
        sys.exit("La URL debe empezar por https://")

    if args.file:
        with open(args.file, "rb") as f:
            size, sha = hash_stream(f)
    else:
        print(f"Descargando {args.url} …", file=sys.stderr)
        req = urllib.request.Request(args.url, headers={"User-Agent": "scribe-models"})
        with urllib.request.urlopen(req) as r:
            total = int(r.headers.get("Content-Length") or 0) or None
            size, sha = hash_stream(r, total)

    entry = {
        "id": args.id,
        "category": args.category,
        "name": args.name,
        "description": args.description,
        "version": args.version,
        "url": args.url,
        "fileName": args.file_name or Path(urlparse(args.url).path).name,
        "sizeBytes": size,
        "sha256": sha,
    }
    if args.license:
        entry["license"] = args.license
    if args.license_url:
        entry["licenseUrl"] = args.license_url
    if args.recommended:
        entry["recommended"] = True

    if not args.write:
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return

    path = Path("manifest.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    models = [m for m in data["models"] if m["id"] != args.id]
    replaced = len(models) != len(data["models"])
    models.append(entry)
    data["models"] = models
    data["updatedAt"] = datetime.date.today().isoformat()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(("Actualizado" if replaced else "Añadido") + f" '{args.id}' en manifest.json")
    print("Ahora: python tools/validate_manifest.py y haz commit + push.")


if __name__ == "__main__":
    main()
