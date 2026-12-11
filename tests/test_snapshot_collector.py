"""Тесты сбора снимков Vanessa на синтетических папках. Запуск: python tests\\test_snapshot_collector.py"""
import os, sys, time, json, shutil, pathlib, tempfile, hashlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import snapshot_collector as sc
import check_manifest_pilot as cm

results = []


def ok(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("OK   " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))


def touch(p, data, mtime=None):
    p = pathlib.Path(p)
    p.write_bytes(data)
    if mtime is not None:
        os.utime(p, (mtime, mtime))


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    va = tmp / "vanessa"; va.mkdir()
    run = tmp / "run"; run.mkdir()
    base_t = time.time() - 1000

    # старый файл от прошлого прогона
    touch(va / "old.png", b"old", base_t)
    base = sc.listing(va)

    # шаг 1: один новый снимок
    touch(va / "s1.png", b"snap-1")
    e1, w1 = sc.collect_after_step(va, run, 1, base)
    ok("шаг 1: один новый снимок собран", len(e1) == 1 and w1 is None and e1[0]["match"] == "new")
    ok("исходный файл Vanessa не тронут (не перемещён, не удалён)", (va / "s1.png").exists() and (va / "old.png").exists())
    ok("копия совпадает с исходником", e1[0]["sha256"] == e1[0]["source_sha256"])
    base = sc.listing(va)

    # шаг 2: два новых снимка -> прикрепляются оба
    touch(va / "s2a.png", b"snap-2a"); touch(va / "s2b.png", b"snap-2b")
    e2, w2 = sc.collect_after_step(va, run, 2, base)
    ok("шаг 2: несколько новых снимков — прикреплены все", len(e2) == 2 and w2 is None)
    base = sc.listing(va)

    # шаг 3: новых нет, снимок не обязателен -> причина
    e3, w3 = sc.collect_after_step(va, run, 3, base, snapshot_required=False)
    ok("шаг 3: нет новых снимков — причина записана", e3 == [] and w3 and w3["status"] == "INFO" and w3["reason"])

    # шаг 4: новых нет, снимок обязателен -> HUMAN-REVIEW
    e4, w4 = sc.collect_after_step(va, run, 4, base, snapshot_required=True)
    ok("шаг 4: нет снимка при обязательном снимке — HUMAN-REVIEW", e4 == [] and w4["status"] == "HUMAN-REVIEW")

    # шаг 5: Vanessa перезаписала файл с тем же именем -> считается изменившимся
    touch(va / "s1.png", b"snap-5-overwritten", time.time() + 5)
    e5, w5 = sc.collect_after_step(va, run, 5, base)
    ok("шаг 5: перезаписанный файл с тем же именем распознан как changed", len(e5) == 1 and e5[0]["match"] == "changed")

    # манифест из собранного
    (run / "protocol.md").write_text("# Протокол (синтетика)\n", encoding="utf-8")
    manifest = {
        "manifest_format": "pilot-md-v2", "run_id": "RUN-SYN-0001", "case_id": "OQ-DOC-002",
        "purpose": "tool-qualification", "gmp_evidence": False,
        "snapshot_source": {"kind": "vanessa-folder", "vanessa_dir": str(va)},
        "protocol_md": {"path": "protocol.md", "sha256": sc.sha(run / "protocol.md")},
        "screenshots": e1 + e2 + e5,
        "steps_total": 5,
        "steps_without_screenshot": [w3, w4],
        "deviation_drafts": [],
    }
    (run / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    errs = cm.check(run)
    ok("собранный манифест проходит проверку", not errs, "; ".join(errs))



    def variant(mut_manifest=None, mut_files=None):
        d = pathlib.Path(tempfile.mkdtemp()) / "r"
        shutil.copytree(run, d)
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        if mut_manifest:
            mut_manifest(m)
        (d / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        if mut_files:
            mut_files(d)
        return cm.check(d)

    # негатив: снимок лежит в папке прогона, но не указан в манифесте
    def drop_entry(m): m["screenshots"] = [s for s in m["screenshots"] if s["step"] != 2 or s["original_name"] != "s2b.png"]
    errs = variant(drop_entry)
    ok("негатив: снимок есть в папке, но отсутствует в манифесте", any("не указан в манифесте" in e for e in errs), str(errs))

    # негатив: снимок изменён после копирования
    def tamper(d):
        f = d / e2[0]["path"]; f.write_bytes(f.read_bytes() + b"x")
    errs = variant(None, tamper)
    ok("негатив: изменённый хеш снимка", any("SHA-256 не совпал" in e for e in errs), str(errs))

    # негатив: снимок из манифеста удалён из папки
    errs = variant(None, lambda d: (d / e1[0]["path"]).unlink())
    ok("негатив: файл снимка из манифеста отсутствует", any(e.startswith("нет файла") for e in errs), str(errs))

    # негатив: копия не совпадает с исходником (source_sha256 другой)
    def bad_src(m): m["screenshots"][0]["source_sha256"] = "f" * 64
    errs = variant(bad_src)
    ok("негатив: копия отличается от исходного снимка Vanessa", any("отличается от исходного" in e for e in errs), str(errs))

    # негатив: обязательный снимок отсутствует, но статус не HUMAN-REVIEW
    def bad_status(m):
        for s in m["steps_without_screenshot"]:
            if s["step"] == 4: s["status"] = "INFO"
    errs = variant(bad_status)
    ok("негатив: обязательный снимок без HUMAN-REVIEW", any("HUMAN-REVIEW" in e for e in errs), str(errs))

    # негатив: старый формат pilot-md-v1
    errs = variant(lambda m: m.update(manifest_format="pilot-md-v1"))
    ok("негатив: старый формат манифеста отвергается", bool(errs))

    shutil.rmtree(tmp, ignore_errors=True)
    bad = [r for r in results if not r[1]]
    print("ИТОГ:", "всё как ожидалось" if not bad else f"провалов: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
