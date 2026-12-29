"""Starting from a kept store: only from a copy whose checksum holds, both forms of a folder copy, and only if every record is there."""
import hashlib, json, os, subprocess

import pytest

from bench import kept


def packed(place, name="store.tar.gz", inside=False):
    (place / "work/store/db").mkdir(parents=True, exist_ok=True); (place / "work/store/db/a").write_text("tea"); to = place / name; to.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "czf", str(to), "-C", str(place / ("work/store" if inside else "work")), "db" if inside else "store"], check=True); to.with_name(to.name + ".sha256").write_text(f"{hashlib.sha256(to.read_bytes()).hexdigest()}  {to.name}\n"); return to


@pytest.mark.parametrize("inside", (False, True))
def test_a_folder_copy_is_unpacked_in_both_forms(tmp_path, inside):
    f = packed(tmp_path, inside=inside); (tmp_path / "new/store").mkdir(parents=True); (tmp_path / "new/store/old").write_text("x"); kept.unpack(f, tmp_path / "new", "store"); assert (tmp_path / "new/store/db/a").read_text() == "tea" and not (tmp_path / "new/store/old").exists()


def test_a_copy_that_was_changed_or_has_no_checksum_is_refused(tmp_path):
    f = packed(tmp_path); assert kept.checked(f) == f; f.write_bytes(f.read_bytes() + b"x")
    with pytest.raises(RuntimeError, match="not the file"):
        kept.checked(f)
    f.with_name(f.name + ".sha256").unlink()
    with pytest.raises(RuntimeError, match="missing"):
        kept.checked(f)


def test_the_copy_after_the_last_writing_is_taken_and_one_kept_by_hand_first(tmp_path):
    with pytest.raises(RuntimeError, match="no copy"):
        kept.copy_in(tmp_path)
    a, b = (packed(tmp_path, f"{d}/store.tar.gz") for d in ("backup", "backup-2-more")); os.utime(a.parent, (1, 1)); os.utime(b.parent, (2, 2)); assert kept.copy_in(tmp_path) == ("folder", [b])
    v = packed(tmp_path, "backup-3-more/sys1222-mirix-x-r1_db.tar.gz"); os.utime(v.parent, (3, 3)); assert kept.copy_in(tmp_path) == ("volumes", [v]); k = packed(tmp_path, "kept/store.tar.gz"); assert kept.copy_in(tmp_path) == ("folder", [k])
    d = packed(tmp_path, "kept/store.dump"); assert kept.copy_in(tmp_path) == ("dump", [d])


def test_every_record_has_to_be_there(tmp_path):
    (tmp_path / "mem0/r1").mkdir(parents=True); s = tmp_path / "mem0/r1"; (s / "store.jsonl").write_text("".join(json.dumps({"text": t}) + "\n" for t in ("one", "two", "two "))); assert kept.same(["two", "one ", "two"], s) == {"records": 3}
    for now, why in ((["one", "two"], "1 records of 3 are missing, 0"), (["one", "two", "two", "new"], "0 records of 3 are missing, 1")):
        with pytest.raises(RuntimeError, match=why):
            kept.same(now, s)


def test_only_named_rows_with_a_copy(tmp_path):
    packed(tmp_path, "run/mem0/r1/kept/store.tar.gz"); assert kept.asked(f"{tmp_path}/run:mem0") == {"mem0": tmp_path / "run/mem0/r1"} and kept.asked("") == {}
    with pytest.raises(RuntimeError, match="no copy"):
        kept.asked(f"{tmp_path}/run:mem0,everos")
    with pytest.raises(SystemExit):
        kept.asked("run")
