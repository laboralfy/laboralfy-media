# laboralfy-media

Vídeos de redes sociales de Laboralfy (laboralfy.com). Este repositorio es público para que Buffer pueda descargar los MP4.

- `videos/AAAA-MM-DD-tema.mp4`: vídeos publicados. Enlace para Buffer: `https://raw.githubusercontent.com/laboralfy/laboralfy-media/main/videos/<archivo>`.
- `guiones/`: guion (JSON) y marcas de tiempo de la voz de cada vídeo, y `serie-laboralfy.json` con los temas de la serie «Así funciona Laboralfy» y cuáles están hechos.
- `tools/render_voz.py`: monta el vídeo vertical (720x1280) con animaciones, subtítulos y la voz. Instrucciones dentro del archivo.

Requisitos: Python 3 con Pillow, ffmpeg y las fuentes Inter en /usr/share/fonts/opentype/inter/.
