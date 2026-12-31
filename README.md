# Descargador de YouTube

Aplicación web para descargar vídeos de YouTube directamente en el dispositivo:

- **Vídeo MP4** por calidad (hasta la máxima que ofrezca el vídeo)
- **Audio MP3** a 320 / 192 / 128 kbps
- Análisis previo del enlace: título, canal, duración, miniatura y tamaños estimados
- Límite de 500 MB por archivo

> Uso personal: descarga solo tus propios vídeos o contenido que tengas permiso para descargar. YouTube puede bloquear algunas peticiones realizadas desde servidores; en ese caso la app muestra el motivo del fallo.

## Cómo funciona

El servidor usa [yt-dlp](https://github.com/yt-dlp/yt-dlp) para obtener y descargar el contenido y ffmpeg para unir vídeo y audio (MP4) o extraer el audio (MP3). El navegador recibe el archivo final con su nombre real mediante el botón «Guardar en el dispositivo».

## Ejecutar en local

Requisitos: Python 3.11+ y ffmpeg instalado.

```bash
pip install -r requirements.txt
python app.py
# http://localhost:5000
```

## Ejecutar con Docker

```bash
docker build -t descargador-de-youtube .
docker run -p 5000:5000 descargador-de-youtube
```

## Despliegue

GitHub guarda el código, pero no ejecuta el servidor: para publicarla en abierto hace falta un servicio con Python y ffmpeg (por ejemplo, un contenedor en Render, Railway o un VPS) usando el `Dockerfile` incluido.
