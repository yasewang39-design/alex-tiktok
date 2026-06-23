# Shared Software

Shared local runtimes, command-line tools, and model caches live here.

Current examples:

- `ffmpeg`: shared video/audio processing binary.
- `ImageMagick`: shared image processing binary.
- `models`: shared model cache root.
- `uv-cache`: shared uv package cache.
- `uv-python`: uv-managed Python runtimes.

Project-specific cloned applications or repositories should stay inside the owning project's `capacity` folder, not here.

`models` may contain empty reserved folders for future downloads. For example, a `VoxCPM` model cache folder is separate from the runnable VoxCPM tool under `D:\TK\capacity\VoxCPM`.
