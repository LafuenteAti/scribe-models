# scribe-models

Catálogo de modelos que la app **Scribe** ofrece para descargar. La app lee
[`manifest.json`](manifest.json) al abrir la pestaña **Modelos**; si añades o
cambias un modelo aquí, aparece en la app sin recompilarla.

Este repo **solo contiene el catálogo**. Los modelos se descargan desde donde
los publican sus autores (Hugging Face, GitHub Releases…). No subas aquí
archivos de modelos, audios, claves ni APK.

## Añadir un modelo nuevo

1. Calcula tamaño y sha256 y añádelo al manifiesto:
   ```
   python tools/add_model.py <URL https del archivo> --id <id-único> \
       --category whisper --name "Nombre visible" \
       --description "Una línea" --license MIT --write
   ```
   (Con `--file ruta` usa un archivo ya descargado en vez de bajarlo.)
2. Comprueba: `python tools/validate_manifest.py`
3. `git commit` y `git push`. La GitHub Action vuelve a validar y comprueba
   que las URLs responden.

En unos minutos (caché de GitHub) la app lo mostrará al abrir Modelos o al
pulsar el botón de refrescar.

## Publicar una versión nueva de un modelo existente

Mantén el mismo `id` y el mismo `fileName`, cambia `url`/`sha256`/`sizeBytes`
y sube `version` ("1" → "2"). La app mostrará **Actualización** a quien lo
tenga instalado.

## Retirar un modelo

Bórralo de `models`. Quien ya lo tenga instalado lo sigue viendo (marcado como
retirado) y puede usarlo o borrarlo.

## Formato

```jsonc
{
  "schemaVersion": 1,            // la app ignora versiones que no conoce
  "updatedAt": "2026-12-15",
  "categories": [                // secciones de la pantalla Modelos
    { "id": "whisper", "title": "Transcripción (voz a texto)",
      "hint": "texto opcional bajo el título", "order": 1 }
  ],
  "models": [
    {
      "id": "whisper-small",     // único y estable: no lo cambies nunca
      "category": "whisper",     // whisper | segmentation | embedding | vad
      "name": "Whisper Small (multilingüe)",
      "description": "Mejor precisión; más lento y pesado.",
      "version": "1",
      "url": "https://…",        // obligatorio https
      "fileName": "ggml-small.bin", // letras, números, . _ - (sin rutas)
      "sizeBytes": 487601967,
      "sha256": "…64 hex…",      // obligatorio: la app verifica la descarga
      "license": "MIT",          // opcional
      "licenseUrl": "https://…", // opcional
      "recommended": true,       // opcional
      "minAppLevel": 1           // opcional: oculta el modelo a apps antiguas
    }
  ]
}
```

### Qué funciona sin tocar la app

- Cualquier modelo **whisper.cpp en formato ggml** (`category: whisper`).
- Modelos de **segmentación** y **reconocimiento de voz** compatibles con
  sherpa-onnx (`segmentation`, `embedding`).
- Modelos **VAD** Silero en formato ggml (`vad`).

Una categoría nueva (otro motor de reconocimiento, por ejemplo) necesita
código en la app: la versión actual la ignora. Cuando la app aprenda a usarla,
sube `kCatalogLevel` en la app y pon `minAppLevel` en el modelo para que las
versiones antiguas no lo muestren.

### Reglas que aplica la app (y `tools/validate_manifest.py`)

- Si el JSON no se puede leer, la app usa la última copia buena guardada en el
  móvil o su catálogo integrado.
- Se descartan una a una las entradas sin `sha256`, con URL no https,
  `fileName` raro, `id`/`fileName` repetidos o categoría desconocida.
- Tras descargar, si el sha256 no coincide, el archivo se borra y el modelo
  anterior sigue intacto.

## Licencias

Este repo solo contiene metadatos. Cada modelo tiene su propia licencia,
indicada en `license`/`licenseUrl`.
