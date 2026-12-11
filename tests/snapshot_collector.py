"""Эталонная логика сбора снимков Vanessa (05 §5.11, версия 0.4.1). СИНТЕТИКА, без стенда.

Инструмент снимков сам не делает. Vanessa складывает снимки в свою папку; инструмент после каждого
шага, до начала следующего, находит новые файлы и КОПИРУЕТ их в папку прогона. Файлы в папке Vanessa
не перемещаются и не удаляются.

Сопоставление: базовый список папки снимается ДО шага (имя -> размер, mtime, sha256). После шага
новыми считаются файлы, которых не было в базовом списке, и файлы с тем же именем, у которых
изменились размер, mtime или sha256 (перезапись).
"""
import hashlib, shutil, pathlib, datetime

MSK = datetime.timezone(datetime.timedelta(hours=3))


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def listing(folder):
    folder = pathlib.Path(folder)
    out = {}
    if folder.is_dir():
        for f in sorted(folder.iterdir()):
            if f.is_file():
                st = f.stat()
                out[f.name] = {"size": st.st_size, "mtime": st.st_mtime, "sha256": sha(f)}
    return out


def diff(baseline, current):
    """Возвращает [(имя, 'new'|'changed')] для файлов, появившихся или изменившихся после базового списка."""
    res = []
    for name, cur in current.items():
        old = baseline.get(name)
        if old is None:
            res.append((name, "new"))
        elif (old["size"], old["mtime"], old["sha256"]) != (cur["size"], cur["mtime"], cur["sha256"]):
            res.append((name, "changed"))
    return res


def collect_after_step(vanessa_dir, run_dir, step, baseline, snapshot_required=False, now=None):
    """Собирает снимки шага. Возвращает (записи screenshots, запись steps_without_screenshot или None)."""
    vanessa_dir, run_dir = pathlib.Path(vanessa_dir), pathlib.Path(run_dir)
    (run_dir / "screens").mkdir(parents=True, exist_ok=True)
    found = diff(baseline, listing(vanessa_dir))
    if not found:
        reason = "новых снимков Vanessa после шага нет"
        rec = {"step": step, "reason": reason, "snapshot_required": bool(snapshot_required),
               "status": "HUMAN-REVIEW" if snapshot_required else "INFO"}
        return [], rec
    copied_at = (now or datetime.datetime.now(MSK)).isoformat(timespec="seconds")
    entries = []
    for i, (name, kind) in enumerate(found, start=1):
        src = vanessa_dir / name
        dst_name = f"step{step:02d}_{i:02d}_{name}"
        dst = run_dir / "screens" / dst_name
        shutil.copy2(src, dst)  # только копирование; исходный файл не трогаем
        st = src.stat()
        entries.append({
            "step": step,
            "path": f"screens/{dst_name}",
            "sha256": sha(dst),
            "source_sha256": sha(src),
            "original_name": name,
            "original_path": str(src),
            "original_mtime": datetime.datetime.fromtimestamp(st.st_mtime, MSK).isoformat(timespec="seconds"),
            "copied_at": copied_at,
            "match": kind,
        })
    return entries, None
