"""Проверка JSON-схем инструмента на СИНТЕТИЧЕСКИХ данных (без стенда и без реальных документов).

Запуск (PowerShell):  python tests\\validate_schemas.py
Требуется: pip install jsonschema
Код возврата 0 — все «хорошие» фикстуры проходят, все «плохие» отвергаются.
"""
import json, sys, pathlib
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
FIX = ROOT / "tests" / "fixtures"
NAMES = {"approval": "approval", "element-map": "element-map", "exec-case": "exec-case", "run": "run", "manifest": "manifest"}

def load(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))

def main():
    bad_total = 0
    for key in NAMES:
        schema = load(SCHEMAS / f"{key}.schema.json")
        Draft202012Validator.check_schema(schema)
        v = Draft202012Validator(schema)
        for f in sorted(FIX.glob(f"{key}.good*.json")):
            errs = list(v.iter_errors(load(f)))
            print(("OK   " if not errs else "FAIL ") + f.name, *[e.message[:90] for e in errs[:3]])
            bad_total += bool(errs)
        for f in sorted(FIX.glob(f"{key}.bad*.json")):
            errs = list(v.iter_errors(load(f)))
            print(("OK   " if errs else "FAIL ") + f.name + " (ожидается отказ)")
            bad_total += (not errs)
    print("ИТОГ:", "всё как ожидалось" if not bad_total else f"расхождений: {bad_total}")
    return 1 if bad_total else 0

if __name__ == "__main__":
    sys.exit(main())
