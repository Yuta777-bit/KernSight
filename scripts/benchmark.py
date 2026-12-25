from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from kernsight.core.database import Store, initialize
from kernsight.core.pipeline import process

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    initialize(root)
    s = Store(root)
    p = s.create("Synthetic", "*.example.org")
    path = root / "fixture.txt"
    path.write_text("".join(f"test{i}.example.org\n" for i in range(100000)))
    start = perf_counter()
    process(s, p, path, False)
    end = perf_counter()
    assert s.one("SELECT count(*) n FROM observations")["n"] == 100000
    before = perf_counter()
    assert len(s.records(p)) == 50
    print(
        f"100000 rows: {end - start:.3f}s; first 50: {(perf_counter() - before) * 1000:.2f}ms"
    )
    s.close()
