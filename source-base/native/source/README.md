# Firehose OCW: 6.101 Fall 2026

The actual Python CAT-SOOP engine shipped by py.mit.edu, with an independent Firehose invitation and progress backend. Pages are generated from a native CAT-SOOP course tree using its template, navigation, stylesheet, and Fall 2026 colors. Course notes are mirrored under their stated licence; lab pages link the official write-up and starter archive.

## Students

Enter the invitation code and choose a lab. Download the original starter ZIP, then select it in the browser runner. Optionally select an edited lab.py. Click Run locally. The browser runs the distributed pytest cases through pinned Pyodide, in a sandboxed frame and disposable worker. It records correctness, profiling, and any calibrated efficiency rules. ZIP, edited source, and the latest 25 runs per lab stay in IndexedDB, keyed by your account and lab. The initial runtime and package downloads use jsDelivr; the application does not upload student source. Export reports and keep local copies of your source and starter files: browser storage can be cleared, and does not transfer to another origin or device.

For unsupported browsers or large labs, download both Firehose Python helper files, put them beside test.py, install the lab dependencies, and run the command on the lab page. Upload the generated JSON report only if you want server-side progress storage. Reports contain results and timings, not source code. Results are local self-study feedback, not independently verified grades.

The server setting FIREHOSE_LOCAL_TEST_RATIO defaults to 1. A value such as 0.7 deterministically selects 70% (rounded up) of the public test cases; remaining checks must not run unless all selected tests and enabled efficiency gates pass. Remote execution is not configured; lower ratios expose pending or blocked status, not a completed result. Keep the ratio at 1 until a real isolated remote executor is deployed. Elapsed times are diagnostic only. The initial calibrated efficiency rule measures Python operation-count growth for Image Processing inversion; other lab-specific efficiency gates require calibration before enforcement.

A private session lasts 30 days. Keep your recovery key private; it restores the same server-saved reports and local browser workspace on the same site and browser. It does not restore files cleared from browser storage. The server stores up to 100 self-reported runs per student. Use isolated browser profiles on shared devices.

## Run locally

Python 3.12 is required for this CAT-SOOP snapshot (its WSGI implementation uses cgi). This does not change the required lab Python version.

1. python3.12 -m venv .venv
2. .venv/bin/pip install -r requirements.txt
3. .venv/bin/python build_course.py
4. .venv/bin/python build_source.py
5. Set FIREHOSE_PUBLIC_ORIGIN=http://127.0.0.1:8091, FIREHOSE_INVITE_CODE, FIREHOSE_SESSION_SIGNING_KEY and optional FIREHOSE_DATA_PATH. For each secret independently generate a string with python -c "import secrets; print(secrets.token_urlsafe(24))". Do not share the signing key, add secrets to Git, or put secrets in deployment logs.
6. .venv/bin/gunicorn --workers 1 --bind 127.0.0.1:8091 app:application
7. .venv/bin/python -m unittest discover -s tests (tests use independent temporary data, no deployment secrets).

## Docker / Railway

Build from this project directory using Docker: docker build -t firehose-catsoop . . Attach a persistent writable volume at /data, use one replica, and expose port 8080 or the host-assigned PORT through an HTTPS reverse proxy. The container initializes permissions, then drops privileges before starting Gunicorn. For a custom host, set FIREHOSE_PUBLIC_ORIGIN to its exact HTTPS origin (no path). Set independent stable secret values for FIREHOSE_INVITE_CODE and FIREHOSE_SESSION_SIGNING_KEY as runtime environment variables. The signing key must persist; rotating it invalidates all recovery keys. Rotating only the invitation code invalidates sessions, but existing recovery keys continue working with the new code.

For Railway, deploy this directory as the Dockerfile service; connect or upload the prepared project source, generate a public HTTPS domain, attach the volume at /data, set the two secrets and configure the /healthz health check under Service Settings. The application uses Railway's RAILWAY_PUBLIC_DOMAIN when the origin is not set explicitly. If Railway enforces a non-root entrypoint UID on an unwritable volume, configure container startup as root (RAILWAY_RUN_UID=0); the included entrypoint drops to UID 10001 before running the server. Keep one replica with the volume. Enable sleep if desired and supported. Students do not need an external account. A secured platform account is only required to operate the hosting dashboard.

Verify externally: /healthz is 200, without a code only the invitation opens, a wrong code does not grant access, the right code opens /fall26/labs, and an uploaded test report persists after another visit with the same cookie. Verify a separate browser does not see those reports; test recovery and confirm volume remains across a server restart. Do not share the invitation until this passes.

Data and backup: use the host's encrypted persistent storage. Protect backups as private. The SQLite database contains opaque student identifiers and reports (public test labels, outcomes and timings), not names, emails or code. The AGPL source archive intentionally excludes the data volume and secrets.

See LICENSES.md and the corresponding-source link in the course.
