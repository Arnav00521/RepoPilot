import pytest

from repopilot.repair.apply_edit import apply_edit, make_copy, read_repo_file


def make_repo(tmp_path, text="if quantity > 10:\n    pass\n"):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "discounts.py").write_text(text, encoding="utf-8")
    return repo


def test_edit_is_applied(tmp_path):
    repo = make_repo(tmp_path)

    apply_edit(repo, {
        "file_path": "discounts.py",
        "old_text": "if quantity > 10:",
        "new_text": "if quantity >= 10:",
        "reason": "test",
    })

    text = (repo / "discounts.py").read_text(encoding="utf-8")
    assert text == "if quantity >= 10:\n    pass\n"

def test_copy_leaves_the_original_untouched(tmp_path):
    repo = make_repo(tmp_path)
    copy = make_copy(repo)

    apply_edit(copy, {
        "file_path": "discounts.py",
        "old_text": "if quantity > 10:",
        "new_text": "if quantity >= 10:",
        "reason": "test",
    })

    original = (repo / "discounts.py").read_text(encoding="utf-8")
    assert original == "if quantity > 10:\n    pass\n"

def test_old_text_that_is_not_in_the_file_is_rejected(tmp_path):
    repo = make_repo(tmp_path)

    with pytest.raises(ValueError):
        apply_edit(repo, {
            "file_path": "discounts.py",
            "old_text": "if quantity > 999:",
            "new_text": "if quantity >= 999:",
            "reason": "test",
        })

def test_old_text_found_twice_is_rejected(tmp_path):
    repo = make_repo(tmp_path, text="x = 1\nx = 1\n")

    with pytest.raises(ValueError):
        apply_edit(repo, {
            "file_path": "discounts.py",
            "old_text": "x = 1",
            "new_text": "x = 2",
            "reason": "test",
        })

    assert (repo / "discounts.py").read_text(encoding="utf-8") == "x = 1\nx = 1\n"

def test_file_that_does_not_exist_is_rejected(tmp_path):
    repo = make_repo(tmp_path)

    with pytest.raises(FileNotFoundError):
        apply_edit(repo, {
            "file_path": "nope.py",
            "old_text": "if quantity > 10:",
            "new_text": "if quantity >= 10:",
            "reason": "test",
        })


def test_path_that_climbs_out_of_the_repo_is_rejected(tmp_path):
    repo = make_repo(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_text("if quantity > 10:\n", encoding="utf-8")

    with pytest.raises(ValueError):
        apply_edit(repo, {
            "file_path": "../outside.txt",
            "old_text": "if quantity > 10:",
            "new_text": "if quantity >= 10:",
            "reason": "test",
        })

    assert outside.read_text(encoding="utf-8") == "if quantity > 10:\n"


def test_read_repo_file_returns_the_text(tmp_path):
    repo = make_repo(tmp_path)

    assert read_repo_file(repo, "discounts.py") == "if quantity > 10:\n    pass\n"


def test_read_repo_file_reads_a_file_in_a_subfolder(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "sub").mkdir()
    (repo / "sub" / "util.py").write_text("x = 1\n", encoding="utf-8")

    assert read_repo_file(repo, "sub/util.py") == "x = 1\n"


def test_read_repo_file_rejects_a_missing_file(tmp_path):
    repo = make_repo(tmp_path)

    with pytest.raises(FileNotFoundError):
        read_repo_file(repo, "nope.py")


def test_read_repo_file_refuses_to_read_outside_the_repo(tmp_path):
    repo = make_repo(tmp_path)
    (tmp_path / "secret.txt").write_text("private\n", encoding="utf-8")

    with pytest.raises(ValueError):
        read_repo_file(repo, "../secret.txt")
