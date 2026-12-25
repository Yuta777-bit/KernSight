# Windows performance observations

Python 3.11.0. Run python scripts/benchmark.py and python scripts/preview.py from the project root with the development environment active.

The first import experiment processed 100,000 synthetic text rows in 19.254 seconds and fetched 50 rows in 4.04 ms. After adding duplicate counts and image associations, a later run during packaging took 34.458 seconds and 10.74 ms respectively. Both checked the stored count. These are individual runs, not a controlled comparison.

In a Qt offscreen test on the example fixture, first render took 4.845 seconds including imports, example insertion and font setup. Switching pages took 15.4 to 251.2 ms excluding the already selected dashboard. Screenshots exceeded 200 ms. Diagnostics dispatched in 106.8 ms with the health check running separately. These measurements exclude animation completion, background job completion and native installer startup. The transition target is not consistently met. No Linux or low-memory machine benchmarks were run.

A separate bundled Windows process opened its native window in 3.437 seconds in a fresh temporary workspace. This was one local run.
