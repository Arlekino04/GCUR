#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import sys
import tarfile
import zipfile
from datetime import datetime
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".mkv", ".avi"}
AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}
TEXT_EXTS = {".txt", ".log", ".csv", ".json", ".xml"}
HTML_EXTS = {".html", ".htm"}
DOC_EXTS = {".pdf"}

TEMPLATE_INDEX = """<!DOCTYPE html>
<html lang=\"ru\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>GCUR Viewer</title>
  <link rel=\"stylesheet\" href=\"assets/styles.css\" />
</head>
<body>
  <header class=\"app-header\">
    <div>
      <h1>GCUR Viewer</h1>
      <p>Локальный просмотр архивов и дампов с мессенджеров.</p>
    </div>
    <div class=\"stats\" id=\"stats\"></div>
  </header>

  <section class=\"controls\">
    <input id=\"search\" type=\"search\" placeholder=\"Поиск по названию файла или пути...\" />
    <div class=\"filters\">
      <button data-filter=\"all\" class=\"active\">Все</button>
      <button data-filter=\"image\">Картинки</button>
      <button data-filter=\"video\">Видео</button>
      <button data-filter=\"audio\">Аудио</button>
      <button data-filter=\"text\">Текст</button>
      <button data-filter=\"html\">HTML</button>
      <button data-filter=\"doc\">Документы</button>
      <button data-filter=\"other\">Другое</button>
    </div>
  </section>

  <main>
    <div id=\"empty\" class=\"empty\">Файлы не найдены. Проверьте архив или фильтры.</div>
    <div id=\"timeline\" class=\"timeline\"></div>
  </main>

  <template id=\"file-card-template\">
    <article class=\"file-card\">
      <div class=\"file-meta\">
        <div>
          <h3 class=\"file-title\"></h3>
          <div class=\"file-path\"></div>
        </div>
        <div class=\"file-info\"></div>
      </div>
      <div class=\"file-preview\"></div>
      <div class=\"file-actions\">
        <a class=\"file-link\" target=\"_blank\" rel=\"noopener\">Открыть файл</a>
        <button class=\"copy-path\">Скопировать путь</button>
      </div>
    </article>
  </template>

  <script src=\"assets/viewer.js\"></script>
</body>
</html>
"""

TEMPLATE_STYLES = """
:root {
  color-scheme: light dark;
  font-family: "Inter", "Segoe UI", system-ui, sans-serif;
  background: #0f172a;
  color: #e2e8f0;
}

body {
  margin: 0;
  min-height: 100vh;
  background: linear-gradient(160deg, #0f172a, #1e293b 60%, #0f172a);
}

.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 32px 12px;
  gap: 16px;
}

.app-header h1 {
  margin: 0 0 6px;
  font-size: 28px;
}

.app-header p {
  margin: 0;
  color: #cbd5f5;
}

.stats {
  background: rgba(148, 163, 184, 0.2);
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  min-width: 180px;
  text-align: right;
}

.controls {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 0 32px 12px;
}

.controls input {
  padding: 12px 16px;
  border-radius: 12px;
  border: none;
  font-size: 15px;
  background: rgba(15, 23, 42, 0.7);
  color: #e2e8f0;
  box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.2);
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.filters button {
  padding: 8px 14px;
  border: none;
  border-radius: 999px;
  background: rgba(148, 163, 184, 0.15);
  color: #e2e8f0;
  cursor: pointer;
  font-size: 13px;
}

.filters button.active {
  background: #38bdf8;
  color: #0f172a;
  font-weight: 600;
}

main {
  padding: 16px 32px 40px;
}

.timeline {
  display: grid;
  gap: 16px;
}

.file-card {
  background: rgba(15, 23, 42, 0.7);
  border-radius: 16px;
  padding: 16px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.4);
  backdrop-filter: blur(12px);
}

.file-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.file-title {
  margin: 0 0 4px;
  font-size: 16px;
}

.file-path {
  font-size: 12px;
  color: #94a3b8;
}

.file-info {
  font-size: 12px;
  color: #94a3b8;
  white-space: nowrap;
}

.file-preview {
  margin-top: 12px;
  border-radius: 12px;
  overflow: hidden;
  background: rgba(148, 163, 184, 0.1);
  padding: 12px;
}

.file-preview img,
.file-preview video {
  max-width: 100%;
  border-radius: 12px;
}

.file-preview pre {
  white-space: pre-wrap;
  font-size: 13px;
  margin: 0;
  color: #e2e8f0;
}

.file-actions {
  display: flex;
  gap: 12px;
  margin-top: 12px;
  flex-wrap: wrap;
}

.file-actions a,
.file-actions button {
  padding: 8px 12px;
  border-radius: 999px;
  border: none;
  background: rgba(56, 189, 248, 0.2);
  color: #e2e8f0;
  font-size: 13px;
  cursor: pointer;
  text-decoration: none;
}

.empty {
  display: none;
  text-align: center;
  color: #94a3b8;
  padding: 40px 0;
}

@media (min-width: 900px) {
  .timeline {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
"""

TEMPLATE_VIEWER = """
const timeline = document.getElementById("timeline");
const searchInput = document.getElementById("search");
const stats = document.getElementById("stats");
const empty = document.getElementById("empty");
const template = document.getElementById("file-card-template");
const filterButtons = document.querySelectorAll(".filters button");
let manifest = [];
let activeFilter = "all";

const formatBytes = (value) => {
  if (value === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const idx = Math.floor(Math.log(value) / Math.log(1024));
  return `${(value / Math.pow(1024, idx)).toFixed(1)} ${units[idx]}`;
};

const renderStats = (items) => {
  const totalSize = items.reduce((sum, item) => sum + item.size, 0);
  stats.innerHTML = `Файлов: <strong>${items.length}</strong><br/>Размер: <strong>${formatBytes(totalSize)}</strong>`;
};

const setEmptyState = (visible) => {
  empty.style.display = visible ? "block" : "none";
};

const buildPreview = (item) => {
  const container = document.createElement("div");
  container.className = "preview-body";

  if (item.type === "image") {
    const img = document.createElement("img");
    img.src = item.path;
    img.alt = item.name;
    container.appendChild(img);
  } else if (item.type === "video") {
    const video = document.createElement("video");
    video.controls = true;
    video.src = item.path;
    container.appendChild(video);
  } else if (item.type === "audio") {
    const audio = document.createElement("audio");
    audio.controls = true;
    audio.src = item.path;
    container.appendChild(audio);
  } else if (item.type === "text") {
    const pre = document.createElement("pre");
    pre.textContent = item.preview || "(текстовый файл без предпросмотра)";
    container.appendChild(pre);
  } else if (item.type === "doc") {
    const iframe = document.createElement("iframe");
    iframe.src = item.path;
    iframe.style.width = "100%";
    iframe.style.height = "360px";
    iframe.title = item.name;
    container.appendChild(iframe);
  } else if (item.type === "html") {
    const link = document.createElement("a");
    link.href = item.path;
    link.textContent = "Открыть HTML в новой вкладке";
    link.target = "_blank";
    link.rel = "noopener";
    container.appendChild(link);
  } else {
    const info = document.createElement("div");
    info.textContent = "Нет предпросмотра. Используйте кнопку \"Открыть файл\".";
    container.appendChild(info);
  }

  return container;
};

const render = () => {
  const query = searchInput.value.trim().toLowerCase();
  const filtered = manifest.filter((item) => {
    const matchesFilter = activeFilter === "all" || item.type === activeFilter;
    const matchesQuery = !query || item.name.toLowerCase().includes(query) || item.path.toLowerCase().includes(query);
    return matchesFilter && matchesQuery;
  });

  timeline.innerHTML = "";
  setEmptyState(filtered.length === 0);
  renderStats(filtered);

  filtered.forEach((item) => {
    const clone = template.content.cloneNode(true);
    clone.querySelector(".file-title").textContent = item.name;
    clone.querySelector(".file-path").textContent = item.directory || "корень";
    clone.querySelector(".file-info").textContent = `${item.typeLabel} · ${formatBytes(item.size)} · ${item.modified}`;

    const previewContainer = clone.querySelector(".file-preview");
    previewContainer.appendChild(buildPreview(item));

    const link = clone.querySelector(".file-link");
    link.href = item.path;

    const copyBtn = clone.querySelector(".copy-path");
    copyBtn.addEventListener("click", () => {
      navigator.clipboard.writeText(item.path).catch(() => {
        alert("Не удалось скопировать путь.");
      });
    });

    timeline.appendChild(clone);
  });
};

const loadManifest = async () => {
  const response = await fetch("manifest.json");
  const data = await response.json();
  manifest = data.files;
  renderStats(manifest);
  render();
};

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    filterButtons.forEach((btn) => btn.classList.remove("active"));
    button.classList.add("active");
    activeFilter = button.dataset.filter;
    render();
  });
});

searchInput.addEventListener("input", render);

loadManifest().catch(() => {
  setEmptyState(true);
});
"""

TYPE_LABELS = {
    "image": "Изображение",
    "video": "Видео",
    "audio": "Аудио",
    "text": "Текст",
    "html": "HTML",
    "doc": "Документ",
    "other": "Файл",
}


def detect_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in TEXT_EXTS:
        return "text"
    if ext in HTML_EXTS:
        return "html"
    if ext in DOC_EXTS:
        return "doc"
    return "other"


def extract_archive(source: Path, target: Path) -> None:
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as archive:
            archive.extractall(target)
        return

    if source.suffix.lower() in {".tar", ".gz", ".tgz", ".bz2", ".xz"}:
        with tarfile.open(source) as archive:
            archive.extractall(target)
        return

    raise ValueError(f"Неподдерживаемый архив: {source.name}")


def copy_directory(source: Path, target: Path) -> None:
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)


def build_manifest(data_dir: Path, output_dir: Path) -> None:
    files = []
    for root, _, filenames in os.walk(data_dir):
        for filename in filenames:
            file_path = Path(root) / filename
            rel_path = file_path.relative_to(output_dir)
            stat = file_path.stat()
            file_type = detect_type(file_path)
            preview = None

            if file_type == "text" and stat.st_size <= 200000:
                try:
                    preview = file_path.read_text(errors="ignore")[:2000]
                except OSError:
                    preview = None

            files.append(
                {
                    "name": filename,
                    "path": rel_path.as_posix(),
                    "directory": file_path.parent.relative_to(data_dir).as_posix(),
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                    "type": file_type,
                    "typeLabel": TYPE_LABELS[file_type],
                    "preview": preview,
                }
            )

    files.sort(key=lambda item: (item["directory"], item["name"]))
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps({"files": files}, ensure_ascii=False, indent=2))


def write_viewer_assets(output_dir: Path) -> None:
    assets_dir = output_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(TEMPLATE_INDEX)
    (assets_dir / "styles.css").write_text(TEMPLATE_STYLES)
    (assets_dir / "viewer.js").write_text(TEMPLATE_VIEWER)


def import_data(source: Path, output_dir: Path, clean: bool) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    data_dir = output_dir / "data"

    if clean and data_dir.exists():
        shutil.rmtree(data_dir)

    if source.is_dir():
        copy_directory(source, data_dir)
    elif source.is_file():
        if data_dir.exists():
            shutil.rmtree(data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        extract_archive(source, data_dir)
    else:
        raise FileNotFoundError(f"Источник не найден: {source}")

    write_viewer_assets(output_dir)
    build_manifest(data_dir, output_dir)


def serve_viewer(output_dir: Path, port: int) -> None:
    os.chdir(output_dir)
    print(f"Сервер запущен: http://localhost:{port}/index.html")
    os.system(f"python3 -m http.server {port}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GCUR Viewer — адаптация дампов для удобного чтения")
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_parser = subparsers.add_parser("import", help="Импортировать архив или папку")
    import_parser.add_argument("source", type=Path, help="Путь к архиву или папке")
    import_parser.add_argument("--out", type=Path, default=Path("viewer"), help="Папка с результатом")
    import_parser.add_argument("--clean", action="store_true", help="Очистить папку перед импортом")

    serve_parser = subparsers.add_parser("serve", help="Запустить локальный сервер")
    serve_parser.add_argument("--out", type=Path, default=Path("viewer"), help="Папка с результатом")
    serve_parser.add_argument("--port", type=int, default=8000, help="Порт для сервера")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "import":
        import_data(args.source, args.out, args.clean)
        print(f"Готово. Откройте {args.out / 'index.html'}")
        return

    if args.command == "serve":
        if not args.out.exists():
            print("Сначала выполните импорт.")
            sys.exit(1)
        serve_viewer(args.out, args.port)


if __name__ == "__main__":
    main()
