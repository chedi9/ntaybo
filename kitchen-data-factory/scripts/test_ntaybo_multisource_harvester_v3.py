import importlib.util
import tempfile
import sys
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("ntaybo_multisource_harvester_v3.py")
spec = importlib.util.spec_from_file_location("ntaybo_v3", SCRIPT)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)

def test_duration_and_placeholder():
    assert mod.parse_duration_minutes("PT1H30M") == 90
    assert mod.parse_duration_minutes(0) == 0
    assert mod.parse_duration_minutes(None) is None
    assert mod.is_placeholder_instruction("step 1")
    assert not mod.is_placeholder_instruction("Bake for 20 minutes.")

def test_qualitative_quantity():
    qty, unit = mod.parse_quantity_measure("To taste")
    assert qty is None and unit == "To taste"
    qty, unit = mod.parse_quantity_measure("1 1/2 cups")
    assert qty == 1.5 and unit == "cups"

def test_zip_flatten_and_markdown():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive_path = root / "sample.zip"
        long_member = "nested/" + ("very_long_folder_name/" * 12) + "recipe.md"
        body = "# Tomato Soup\n\n## Ingredients\n- 2 cups tomatoes\n- Salt to taste\n\n## Instructions\n1. Simmer the tomatoes.\n2. Blend until smooth."
        with zipfile.ZipFile(archive_path, "w") as zf:
            zf.writestr(long_member, body)
        source = mod.RemoteDatasetSource()
        files = source._extract_zip(archive_path, root / "cache", lambda *_: None)
        assert len(files) == 1
        assert len(str(files[0])) < 240
        assert files[0].read_text(encoding="utf-8") == body
        ingredients, steps = mod._parse_archive_markdown(body)
        assert len(ingredients) == 2
        assert len(steps) == 2

def test_duplicate_diagnostics():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        paths = mod.Paths(root, root/"recipes.json", root/"ingredients.json", root/"images", root/"backups")
        paths.recipes.write_text('[{"id":"existing","title_en":"Tomato Soup"}]', encoding="utf-8")
        paths.ingredients.write_text('[]', encoding="utf-8")
        store = mod.ImportStore(paths, dry_run=True)
        recipe = {"id":"new-id","title_en":"Tomato Soup","source_name":"test","source_records":[]}
        assert store.ingest(recipe, False, lambda *_: None) == "duplicate"
        assert store.audit_events[-1]["reason"] == "normalized_title_match"

if __name__ == "__main__":
    tests = [test_duration_and_placeholder, test_qualitative_quantity,
             test_zip_flatten_and_markdown, test_duplicate_diagnostics]
    for test in tests:
        test()
        print(f"PASS: {test.__name__}")
    print(f"All {len(tests)} tests passed.")
