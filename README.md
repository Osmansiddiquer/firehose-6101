# Firehose 6.101

Fundamentals of Programming (6.101), an independent course platform for the Firehose OCW community. [Live course](https://firehose-6101.vercel.app).

## What it includes

- Genuine CAT-SOOP-rendered course interface; 15 licensed readings with 131 exercises, all checked in the browser with explanations. Input is saved locally in the browser.
- Image Processing is a full original lab with its own starter code, pictures, tests and speed checks. The other 10 labs still have independently written implementation guides, a local Python editor, autosave/export, and browser-based execution of the original publicly distributed tests using Pyodide.
- Start lab transfers the official starter ZIP on demand from the course provider. No ZIP archives or student solutions are stored in this repository; a manual import fallback is available.
- Invitation-only access and optional private server-side records of test outcomes. Student source and answers stay on the device. Local test ratio defaults to 1. Remote grading is not configured; private staff tests are not reproduced. The efficiency rule currently calibrated for image inversion uses machine-neutral operation growth, not wall-clock thresholds.

## Editing the readings

Each reading is a plain HTML file in `content/readings/`; changes show up without a build step. `content/media/` holds figures and videos, `content/answers.json` holds answers and explanations, and `content/grader/` checks the exercises where students write Python. The grader counts steps instead of timing, and rejects answers that do far more work than needed. The older `source-base/readings/`, `practice_controls.py`, `practice-controls.json` and `practice-keys.json` are only inputs to the original bundle and no longer affect the reading pages.

`content/notes.json` holds the "Firehose note" reminders shown in the readings: for each reading, a section anchor and the text that goes at the end of that section. In labs, write them as `<ask>…</ask>`.

Answers are sent to the browser so that checking works without a server. Treat these exercises as practice, not graded work.

`npm run dev` starts a local copy. `npm test` runs the server and grader tests. `npm run test:browser` answers every exercise in Chromium (needs Playwright).

## Editing the labs

Labs are being rebuilt one at a time in `content/labs/<lab>/`. A lab found there replaces the older guide.

- `lab.html` is the write-up. `<question>` tags become exercise boxes, with answers in `content/answers.json`.
- `lab.py` is the starter code and `cases.py` holds the tests. Students get the same files on the page and in the ZIP download, which the server builds on request.
- `content/grader/labs.py` runs the tests, `meter.py` counts steps for speed tests, and `labkit.py` reads and shows pictures.

Reference solutions are not in this repository, because it is public. `LAB_SOLUTIONS=<folder> npm test` checks them, along with common wrong answers.

## Progress

`lib/progress.mjs` builds the Progress page and the list of everything that can be completed. `content/web/tracker.js` finds solved questions and test results in the browser, and joins them with one small private file per student in the Blob store. That file says only what is done; it never holds answers or code. A student can also give a name on that page, which is kept in a second small file. The results are self-reported, so do not use them as grades.

## Instructor page

`/instructor` shows what each student has completed (`lib/instructor.mjs`). It stays closed until the server setting `FIREHOSE_INSTRUCTOR_CODE` holds a code of at least 16 letters, digits, `-` or `_`, and the site is deployed again. Use a different code from the invitation code, and never commit it. Changing the code closes the page for everyone who had it open.

## Exams

`lib/exams.mjs` builds the exam page. MIT's past exams are linked, not copied. Our own exam shows as locked until the server setting `FIREHOSE_EXAM_URL` holds its https address and the site is deployed again. Remove the setting to lock it again. The lock only hides the address, so set the permissions on the exam itself, too. Never commit the exam or its address: this repository is public.

## Deploy and run

Runtime settings: FIREHOSE_INVITE_CODE (random at least 16 characters), independent FIREHOSE_SESSION_SIGNING_KEY (at least 32 characters), FIREHOSE_LOCAL_TEST_RATIO (1), and a connected PRIVATE Vercel Blob store (standard BLOB_READ_WRITE_TOKEN or supported OIDC). Never store these secrets in Git. Deploy on Node 22, no framework preset. Routes are gated by the server handler; do not put the payload in a public directory.

Run `npm ci` and `npm test`. This tests the entrypoint against simulated private storage and checks invitation, session and recovery behavior. The generated payload modules in lib/ contain CAT-SOOP pages and assets; the editable lab and practice data, scripts and source-base/ provide the build inputs.

To regenerate: run `python source-base/scripts/assemble_course.py` to build source-base/course.json from the editable reading files. Copy that course.json into a temporary copy of source-base/native/source, obtain the matching unmodified CAT-SOOP engine from https://py.mit.edu/_util/source.zip (19.0.6+git.74.29693f45; confirm version and source notices), extract into its catsoop-src directory, then create a Python 3.12 virtual environment and install requirements. Run build_course.py from that directory. Run source-base/scripts/render_native.py with the temporary native build directory as argument using that environment, from the source-base directory; create dist/server under source-base and run its scripts/bundle.py. Run build_payload.py source-base with the same environment (install lxml if needed). Generated pages and assets are compressed into lib/part-*.mjs; all route access still requires the invite.

## Licensing

Source integration: AGPL v3+. See LICENSES.md and upstream license notices. MIT 6.101 Fall 2026 readings are adapted under their stated CC BY-SA 4.0 terms, credited on each page. Lab guides are independently written; original publicly distributed starter archives and additional resources are linked or transferred directly on request. No private student submission, instructor-only material, or credentials belong in this repo. Firehose is not affiliated with MIT.
