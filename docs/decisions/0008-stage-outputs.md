# 0008 Stage outputs: keys, safe completion and provenance

**Status:** Proposed, 23 Nov 2026. Built as proposed, so that it can be tested on the Kenya runs.

## Context

A stage must be safe to rerun: it skips work that is already done, and it never leaves a half-written output where a finished one is expected. The scaffold had one hash for the whole settings file. A review on 23 Nov 2026 found three problems with that.

1. **Too much rebuilt.** Renaming a run, or changing a setting that only a later stage reads, changed the hash. The dekadal cube would be rebuilt for a change that cannot affect it.
2. **No definition of "finished".** Nothing said when an output directory is complete.
3. **Weak provenance.** The git commit was read from the directory the command was started in, not from the code that ran, and there was no flag for uncommitted changes.

## Decision

**Each stage has its own key.** The key is a SHA-256 of:

- the stage's name and version number;
- the run settings the stage declares that it uses;
- the pinned revisions of the sources it reads;
- the keys of the stages it reads;
- for a stage that reads the loss-function snapshot shipped with the package (`seasons`), the snapshot's checksum (added 17 Dec 2026, Pete: "Fix and rebuild"; before, a remade snapshot without a version bump would have reused the old output).

Two runs that agree on all of these get the same key. Nothing else in the settings file matters to that stage. The version number is raised by hand when a code change would alter the output for the same settings.

**An output lives at `<data root>/<run name>/<stage>/<first 16 characters of the key>`.**

**A stage builds in a temporary directory beside the final one** (`<key>.partial-<random>`). The provenance record is written last. The directory is then renamed to its final name, which is a single step for the file system. So:

- a directory with the final name is always a finished output;
- a failed or interrupted build leaves nothing at the final name, and its leftovers are removed on the next run;
- "is this stage done?" has one answer: the final directory holds `provenance.json`.

**A stage that can carry on does.** `acquire` reads thousands of objects over the network for an Africa run, and a dropped connection near the end should not cost the whole download. A stage marked as resumable builds under a fixed temporary name (`<key>.partial`) and keeps it when a build is interrupted. What it has done so far is noted in a file beside that directory, never inside the output. The next run reads back what is there, checks it again, and fetches only the rest. A failed check is different: the data is the problem, and the unfinished directory is removed.

A forced rebuild (`--force`) of such a stage starts from nothing and leaves a marker, `<key>.forced`. If it is interrupted, the next run carries it on, forced or not, and the old output stays in place until the new one is complete.

**One build of an output at a time.** A lock file beside the output (`<key>.lock`) stops a second process from building the same output. Once it holds the lock a process looks again, in case another finished the output in the meantime. If a build is killed outright the lock stays and has to be deleted by hand; the error message says so.

**The provenance record** (`provenance.json`) holds the stage, its version and key, the run name, the settings the stage used, the hash of the whole settings file, the keys of the stages it read, the pinned sources, the code version, the git commit and whether the checkout had uncommitted changes, the time, the versions of the main libraries, and what the stage reports about its output (sizes, counts, check results).

**The git commit is the commit of the code that ran.** It is read before the build starts, and looked up from where the package's files are. It is empty when those files are not tracked in a git checkout, or when the checkout has no commit yet.

**Sources are pinned to a full commit hash.** A branch or tag name is rejected, because what it points to can change. Each source names its store and its variable. The sources a run needs are named in the settings (`rainfall`, `tmax`), so a misspelt name is an error.

**Exit status** separates the cases a script needs to tell apart:

| Status | Meaning |
|---|---|
| 0 | Built, or already up to date |
| 1 | Invalid settings, a missing input stage, or no data directory |
| 2 | Wrong usage |
| 3 | The stage is not built yet |
| 4 | The data failed a check. Nothing was written |

## Consequences

- Changing the temperature ladder rebuilds the dekadal cube and not the daily copy. Renaming a run rebuilds nothing, although the outputs then live under the new name and are built once there.
- Outputs of old settings stay on disk until someone removes them. A command to list and clear them is not built.
- The data root is a directory on a local or mounted file system. Renaming a directory in one step is not available on object storage, so writing stage outputs straight to S3 needs a different completion rule. Published files are a separate step (the `publish` stage).
- `publish` should refuse an output whose record has no commit or has uncommitted changes. Not built.
- Outputs are pinned by their key and by the source revisions in the record, not by their content. A list of the objects in an output with their sizes and SHA-256, written with the record, would let a copy be verified. Not built: it belongs with `publish`. Icechunk, a versioned Zarr store, was considered for this and set aside for now, because GDAL, QGIS and R cannot read its layout.
- The stage version is a number a person has to remember to raise. A change that alters outputs without raising it would be silently skipped. The review suggested no automatic alternative that is safe.
