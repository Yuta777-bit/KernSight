import pytest

from kernsight.core.database import Store, initialize
from kernsight.core.pipeline import process
from kernsight.services.screenshots import attach, directory, gallery, read_image


def test_new_review(tmp_path):
    initialize(tmp_path)
    s = Store(tmp_path)
    p = s.create("Review", "example.org")
    path = tmp_path / "test.txt"
    path.write_text("example.org")
    process(s, p, path, False)
    key = s.records(p)[0]["key"]
    s.review(p, key, "Manually verified", "Old observation")
    assert s.summary(p)[0]["verification"] == "Manually verified"
    process(s, p, path, False)
    assert s.records(p)[0]["state"] == "Unverified"
    assert s.records(p)[0]["notes"] == ""
    assert s.summary(p) == [
        {"verification": "Unverified", "severity": "Unspecified", "total": 1}
    ]
    assert s.records(p, severity="Low") == []
    assert s.one("select notes from reviews")["notes"] == "Old observation"
    s.close()


def test_attachment(tmp_path):
    from PIL import Image

    initialize(tmp_path)
    s = Store(tmp_path)
    p = s.create("Review", "example.org")
    path = tmp_path / "test.txt"
    path.write_text("example.org")
    process(s, p, path, False)
    image = tmp_path / "image.png"
    Image.new("RGB", (330, 200)).save(image)
    key = s.records(p)[0]["key"]
    ref = attach(s, p, key, image)
    assert gallery(s, p)[0]["reference"] == ref
    assert gallery(s, s.create("Separate")) == []
    assert s.records(p)[0]["attachments"] == ref
    assert read_image(directory(s, p) / ref, True).width == 288
    with pytest.raises(OSError):
        attach(s, p, key, path)
    s.close()
