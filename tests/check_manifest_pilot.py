"""Проверка manifest.json пилота MD против папки прогона (05 §5.10, версия 0.4.1).

Запуск:  python tests\\check_manifest_pilot.py <папка прогона>
Проверяет:
  1) схема manifest.json (pilot-md-v2);
  2) protocol.md существует и его SHA-256 совпадает;
  3) каждая копия снимка из манифеста существует в папке прогона и её SHA-256 совпадает;
     source_sha256 (исходный файл Vanessa) равен sha256 копии;
  4) каждый файл в screens/ указан в манифесте (снимок, не попавший в манифест, — ошибка);
  5) пути копий и пары (шаг, исходное имя) не повторяются;
  6) каждый шаг 1..steps_total либо имеет снимок, либо перечислен в steps_without_screenshot с причиной;
     шаг не может быть одновременно со снимком и в списке без снимка;
  7) шаг без снимка, где снимок был обязателен (snapshot_required=true), имеет status HUMAN-REVIEW.
Код 0 — всё совпало.
"""
import hashlib, json, sys, pathlib
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(run_dir):
    run_dir = pathlib.Path(run_dir)
    m = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schemas" / "manifest.schema.json").read_text(encoding="utf-8"))
    errors = [e.message for e in Draft202012Validator(schema).iter_errors(m)]
    if errors:
        return errors

    p = run_dir / m["protocol_md"]["path"]
    if not p.is_file():
        errors.append("нет файла protocol.md")
    elif sha(p) != m["protocol_md"]["sha256"]:
        errors.append("SHA-256 не совпал: protocol.md")

    listed = set()
    seen_src = set()
    for s in m["screenshots"]:
        if s["path"] in listed:
            errors.append(f"копия указана дважды: {s['path']}")
        listed.add(s["path"])
        key = (s["step"], s["original_name"])
        if key in seen_src:
            errors.append(f"исходный снимок указан дважды для шага {s['step']}: {s['original_name']}")
        seen_src.add(key)
        f = run_dir / s["path"]
        if not f.is_file():
            errors.append(f"нет файла {s['path']}")
        elif sha(f) != s["sha256"]:
            errors.append(f"SHA-256 не совпал: {s['path']}")
        if s["source_sha256"] != s["sha256"]:
            errors.append(f"копия отличается от исходного снимка Vanessa: {s['path']}")

    screens = run_dir / "screens"
    if screens.is_dir():
        for f in sorted(screens.rglob("*")):
            if f.is_file():
                rel = f.relative_to(run_dir).as_posix()
                if rel not in listed:
                    errors.append(f"снимок в папке прогона не указан в манифесте: {rel}")

    with_shot = {s["step"] for s in m["screenshots"]}
    without = {s["step"]: s for s in m.get("steps_without_screenshot", [])}
    missing = [n for n in range(1, m["steps_total"] + 1) if n not in with_shot and n not in without]
    if missing:
        errors.append(f"шаги без снимка и без причины: {missing}")
    both = with_shot & set(without)
    if both:
        errors.append(f"шаг одновременно со снимком и в списке без снимка: {sorted(both)}")
    for n, s in without.items():
        if s.get("snapshot_required") and s.get("status") != "HUMAN-REVIEW":
            errors.append(f"шаг {n}: снимок был обязателен, но статус не HUMAN-REVIEW")
    return errors


if __name__ == "__main__":
    errs = check(sys.argv[1])
    print("OK" if not errs else "FAIL: " + "; ".join(errs))
    sys.exit(0 if not errs else 1)
