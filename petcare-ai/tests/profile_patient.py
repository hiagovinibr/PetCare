"""Profile the clinical record on a temporary SQLite database with synthetic data."""

import cProfile
import os
import pstats
import statistics
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    os.environ.update(PETCARE_DEMO="1", DATABASE_URL="", PETCARE_ENV="", VERCEL="")
    import app
    import db

    with tempfile.TemporaryDirectory() as root:
        db.DB = Path(root) / "profile.sqlite3"
        db.seed_demo()
        with db.db(True) as con:
            vet = db.row(con, "SELECT id,clinic_id FROM users WHERE email='vet@demo.invalid'")
            pet = db.row(con, "SELECT id FROM pets WHERE name='Thor'")["id"]
            session_token = "local-benchmark"
            con.execute("INSERT INTO sessions VALUES(?,?,?,?,?)",
                        (db.token_hash(session_token), vet["id"], "csrf", db.days_from(1), 1))
            encounters = [f"profile-encounter-{i:03d}" for i in range(250)]
            con.executemany(
                "INSERT INTO encounters(id,pet_id,clinic_id,author_id,occurred_on,created_at) VALUES(?,?,?,?,?,?)",
                [(item, pet, vet["clinic_id"], vet["id"], "2025-01-01", "2025-01-01T12:00:00+00:00")
                 for item in encounters],
            )
            con.executemany(
                "INSERT INTO amendments(id,encounter_id,author_id,body,created_at) VALUES(?,?,?,?,?)",
                [(f"{item}-{n}", item, vet["id"], "Adendo fictício", f"2025-01-01T12:{n:02d}:00+00:00")
                 for item in encounters for n in range(3)],
            )
        request = SimpleNamespace(method="GET", cookies={app.COOKIE: session_token})

        def fetch():
            result = app.patient_detail(request, pet)
            assert len(result["encounters"]) == 252
            assert sum(len(enc["amendments"]) for enc in result["encounters"]) == 750

        for _ in range(5):
            fetch()
        samples = []
        for _ in range(30):
            start = time.perf_counter()
            fetch()
            samples.append((time.perf_counter() - start) * 1_000)

        profile = cProfile.Profile()
        profile.enable()
        for _ in range(20):
            fetch()
        profile.disable()
        print(f"p50_ms={statistics.median(samples):.3f} p95_ms={sorted(samples)[28]:.3f} n={len(samples)}")
        pstats.Stats(profile).strip_dirs().sort_stats("cumulative").print_stats(16)
        if len(sys.argv) > 1:
            profile.dump_stats(sys.argv[1])


if __name__ == "__main__":
    main()
