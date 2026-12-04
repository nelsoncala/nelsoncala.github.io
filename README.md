# nelsoncala.github.io
Academic website of Nelson Cala-Moreno, PhD.

## Cómo actualizar el CV

Todos los datos del CV están en **`cv.json`**. No edites a mano `index.html`,
`portfolio.html` ni los PDFs de `downloads/`: se generan desde `cv.json` y
cualquier cambio manual se pierde en la siguiente generación.

1. Edita `cv.json` (contacto, indicadores, publicaciones, experiencia, tesis…).
2. Al hacer merge a `main`, GitHub Actions (`.github/workflows/build-cv.yml`)
   regenera las dos páginas y los 3 PDFs y los guarda en el repo.

El número de publicaciones indexadas se calcula solo (publicaciones con
`"type": "peer_reviewed"`). En el texto, `*así*` sale en cursiva y `**así**` en negrita.

Para cambiar el diseño: plantillas en `cv-build/templates/`.

### Generar en tu equipo (opcional)

```
pip install -r cv-build/requirements.txt
python -m playwright install chromium
python cv-build/build.py
```
