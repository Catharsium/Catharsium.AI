---
name: update-3d-printing-queue
description: "Update estimated print-time (hours) on jobs in the user's \"Print Queue\" Artifact from the sliced .gcode.3mf files in the OneDrive 3D Printing folder. Use when asked to update/refresh/sync the print queue times."
---

# Update 3D Printing Queue

The user tracks 3D-print jobs in a published Artifact called **"Print Queue"** (favicon 🖨️) in the "3d Printing" project. This skill finds each job's matching sliced export file in OneDrive **by job name**, and refreshes the estimated print-time (`hours`) field from it.

`fileRef` is an internal-only field this skill owns. It is **not** shown or editable anywhere in the Print Queue UI — the user can't see or type it there — so it must always hold a plain path (never a URL, never anything meant for display): a path **relative to the "3D Printing" OneDrive folder root**, e.g. `Boxes/Wolfbox MF200 box (Gridfinity).gcode.3mf`. Once a job has a working `fileRef`, later runs of this skill can reuse it directly instead of searching again.

## 1. Open the artifact and read its state

- Known URL (try first): in `~/.claude/update-3d-printing-queue.local.md`, see the example next to this skill. If that file is missing, as in a cloud session, use the task prompt or what you know about the user. Call `Artifact` with `action: "read"` and that `url`.
- If there is no known URL, that fails, or the title isn't "Print Queue", call `Artifact` with `action: "list"` (default scope, i.e. the user's own artifacts) and find the row titled "Print Queue" instead — use its URL from then on, and mention it in the report so the user can update the local settings.
- The raw HTML has a `<script id="state-data" type="application/json">{"jobs":[...]}</script>` block. Parse that JSON — it is the single source of truth for the queue.

## 2. Job schema

Each entry in `jobs` looks like:

```json
{"id":"...","name":"...","material":"...","materialType":"...","colors":[...],"hours":4.04,"priority":"normal","notes":"","done":false,"createdAt":"...","example":false,"recipient":"...","fileRef":"Boxes/Wolfbox MF200 box (Gridfinity).gcode.3mf","quantity":1,"completed":0}
```

- `done: false` → the job is in the **Queue** section. `done: true` → it's in the **Finished** section.
- `name` is the primary signal used to find the matching sliced file (see step 3) — the UI no longer collects a filename or file path from the user at all.
- `fileRef`, when present, is a path relative to the "3D Printing" folder root that this skill previously resolved for this job. It may be empty/missing (never resolved yet, or the job is new).
- `hours` is the estimated print time in hours (float), or `null` if unknown.
- Leave every other field (`material`, `materialType`, `colors`, `quantity`, `completed`, `priority`, `notes`, `recipient`, `createdAt`, `example`, `id`) exactly as-is — this skill only ever touches `hours` and `fileRef`.

## 3. Find each job's sliced file, by name (on the user's computer)

This part runs on the user's computer via the device bridge, not in the cloud workspace — the 3mf files live in the user's OneDrive.

- If no folder is connected yet this session, call `device_request_folder_access` for `~/Library/CloudStorage` (the OneDrive folders live there on macOS as `OneDrive-Personal`, `OneDrive-Persoonlijk`, etc.). The one that actually holds the "3D Printing" folder is `OneDrive-Personal`. Note the mount prefix `device_list_dir`/`get_device_info` reports this session (it can vary run to run) — call it `MOUNT` below, e.g. `$HOME/mnt/CloudStorage/OneDrive-Personal/3D Printing`.

- **Check cached `fileRef` first.** For any job whose `fileRef` is already set, check with `device_bash` whether `"$MOUNT/<fileRef>"` still exists. If it does, use it directly for step 5 — skip searching for this job entirely. If it doesn't (renamed/moved/deleted), clear that job's `fileRef` in memory and fall through to searching it below like any other job.

- **List every candidate once.** For all jobs that still need a match, run a single recursive listing for the whole folder rather than searching per job:
  ```
  find "$MOUNT" -iname "*.gcode.3mf"
  ```
  Reuse this one listing for every job in this run.

- **Normalize for comparison.** For the job name and for each candidate's filename: drop a leading underscore, strip the `.gcode.3mf` extension, replace `_`/`-` with spaces, collapse repeated whitespace, trim, and lowercase.

- **Score each job against the candidate list:**
  - **High confidence (auto-accept, no need to ask):** the normalized candidate filename equals the normalized job name, or one fully contains the other (allow a trailing plate/version suffix such as " plate 1", " v2", " (1)"). If exactly one candidate qualifies, use it automatically. If more than one file normalizes to the same thing (duplicates in different subfolders), don't guess — treat it as needing confirmation instead, listing those duplicates as the candidates.
  - **Otherwise, rank possibilities:** split the normalized job name into significant words (drop tiny stopwords like "the", "a", "an", "and", "of"). Score every candidate by how many of those significant words it also contains (case-insensitive), keep only candidates that share at least one word, and take the top 3 by score (break ties by the smallest length difference to the job name).
    - If there's at least one such candidate, this job needs the user's confirmation — go to step 4.
    - If there are zero candidates sharing any significant word with the job name, treat it as "no match found": leave `hours` and `fileRef` untouched and note the job in the final summary, exactly as when a match genuinely can't be found.

## 4. When a match isn't certain, ask

For every job that only produced possible (not high-confidence) candidates, ask the user which one is right using `AskUserQuestion`. Batch up to 4 jobs' questions into a single `AskUserQuestion` call (one `questions` entry per job); if there are more than 4 such jobs, make multiple calls.

- Phrase each question along the lines of "Which sliced file matches '<job name>'?", with one option per candidate showing its path relative to the "3D Printing" folder (e.g. `Boxes/Chord wheel v2.gcode.3mf`). The tool always offers an "Other" choice for the user to type something else — treat picking "Other" (or otherwise indicating none apply) as "no match": leave `fileRef`/`hours` untouched and note it as unresolved in the summary.
- If the user confirms one of the listed candidates, treat it exactly like a high-confidence match: use that file for step 5, and record its relative path in `fileRef`.
- If `AskUserQuestion` isn't available in this session (e.g. a scheduled/unattended run), don't guess or silently pick the top candidate — treat every such job the same as "no match found," and list the candidates you would have asked about in the final summary so the user can resolve them by hand or on a future interactive run.

## 5. Extract the estimated duration

- For whichever file was resolved for a job (from a cached `fileRef`, a high-confidence match, or the user's confirmation), extract its estimated duration. A Bambu Studio / OrcaSlicer `.gcode.3mf` is a zip archive whose `Metadata/slice_info.config` contains one `<metadata key="prediction" value="SECONDS"/>` entry per plate. Sum every `prediction` value in the archive (a multi-plate project's total time is the sum of its plates), then convert seconds → hours (÷3600), rounded to 2 decimals. One-liner via `device_bash`:
  ```
  python3 -c "import zipfile,re,sys
z=zipfile.ZipFile(sys.argv[1])
names=[n for n in z.namelist() if n.lower().endswith('slice_info.config')]
data=''.join(z.read(n).decode('utf-8','ignore') for n in names)
secs=sum(int(v) for v in re.findall(r'prediction\"\s+value=\"(\d+)\"', data))
print(secs)" "<matched path>"
  ```
- Cloud-only OneDrive files can take a moment to download on first read — use a longer `device_bash` timeout (60–120s) and retry once on timeout rather than giving up immediately.
- If `Metadata/slice_info.config` or the `prediction` key isn't present (e.g. a non-Bambu/Orca export), don't guess — treat it the same as "no match found" for this run (leave `hours` untouched) and mention it in the summary.
- Whenever a job's resolved file's relative path differs from its current `fileRef` (a fresh match, a re-confirmed match, or the very first match for that job), update `job.fileRef` to that relative path so the next run can skip searching for it.

## 6. Apply the overwrite rule (the actual point of this skill)

For every job where a new time was successfully extracted in step 5:

- **Queue item** (`done === false`): **always overwrite** `hours` with the new value, even if it already had one.
- **Any non-Queue item** (`done === true`, i.e. Finished, and generally anything not in the Queue): **only fill `hours` if it is currently `null`/missing**. Never overwrite an existing value on a Finished (or other non-Queue) item.

For jobs where no new time was found (no match, ambiguous match declined, or unreadable file), never touch or clear the existing `hours` value — and never clear an existing `fileRef` just because this run's search didn't need it.

## 7. Rewrite and republish the artifact

- Re-serialize the full `jobs` array with the updated `hours` and `fileRef` values, changing nothing else — same field order/values otherwise, same jobs, same order.
- Rebuild the complete HTML document exactly as the artifact's own `buildFullHTML` does: same `<title>`, the same fonts `<link>`, the same `<style>` block, and the new JSON dropped into the `<script id="state-data" type="application/json">` tag with `<` escaped as `<` (so it can't break out of the script tag) — then the same inline `<script>` body unchanged. Write this to a local file.
- **Before publishing, re-read the live artifact** (`Artifact`, `action: "read"`, the same URL) to check whether the user (or another session) changed the queue while this skill was running — merge any such changes so nothing is lost, per the Artifact tool's own conflict-handling guidance, rather than blindly overwriting.
- Publish it with `Artifact`, `action: "publish"`, the local `file_path`, and `url` set to the Print Queue artifact's URL so it updates in place. Don't pass `favicon` — omitting it keeps the existing 🖨️ emoji.

## 8. Report back (in Dutch, the user's preferred language)

Summarize plainly:
- which Queue items got their time overwritten (old → new), naming the matched file by its short filename (not the full internal path),
- which Finished/other items got a time filled in for the first time,
- which jobs the user confirmed a match for via a question, and what got recorded,
- which jobs had no confident match at all — no `fileRef` and no candidates sharing a word with the name — so nothing changed for them,
- which jobs were left unresolved because the user picked "Other" or (in an unattended run) `AskUserQuestion` wasn't available — list the candidate filenames you considered for each, so the user can resolve them by hand or on the next interactive run.

Don't narrate the mechanics (zip parsing, mount paths, normalization) unless something went wrong and the user needs to know why a specific job wasn't updated.
