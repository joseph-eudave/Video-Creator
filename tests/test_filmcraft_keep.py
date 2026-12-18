from engines import filmcraft


def _project(tmp_path, text="pipeline output"):
    p = tmp_path / "edit" / "lesson.fcproj"
    p.parent.mkdir(parents=True)
    p.write_text(text, encoding="utf-8")
    return p


def test_untouched_project_is_replaced(tmp_path):
    p = _project(tmp_path)
    p.with_name(p.name + ".sha256").write_text(filmcraft._digest(p), encoding="utf-8")
    assert filmcraft.set_aside_if_edited(p) is None
    assert not p.exists()


def test_hand_edited_project_is_kept(tmp_path):
    p = _project(tmp_path)
    p.with_name(p.name + ".sha256").write_text(filmcraft._digest(p), encoding="utf-8")
    p.write_text("pipeline output + my cuts", encoding="utf-8")
    kept = filmcraft.set_aside_if_edited(p, stamp="20261211-090000")
    assert kept and kept.read_text(encoding="utf-8") == "pipeline output + my cuts"
    assert kept.parent.name == "kept" and not p.exists()


def test_project_without_a_record_is_kept(tmp_path):
    p = _project(tmp_path)                                   # built before this fix: can't tell, so keep it
    assert filmcraft.set_aside_if_edited(p, stamp="x").exists()


def test_no_project_is_fine(tmp_path):
    assert filmcraft.set_aside_if_edited(tmp_path / "missing.fcproj") is None
