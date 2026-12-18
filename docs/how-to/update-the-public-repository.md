# Update the public repository

The maintainer's machine holds two lines of this repository:

- **`main`, the full local history.** Its early commits hold material that may not be published: the Concern Worldwide (2017) crop table and per-station GSOD values. It is never pushed, to any remote, in any form.
- **`public`, the public line.** It started as one commit with no parents, holding the same files as `main` on 17 Dec 2026. It is what GitHub shows as `main`.

Every commit on `main` since then holds publishable files, so a change can be copied onto `public` without bringing the history with it. This routine was adopted on 18 Dec 2026 (Pete: "Adopt with guard").

## 1. Work on `main`

Commit as usual. Run `make check` and `make docs` first.

## 2. Copy the change onto `public`

Cherry-pick in a separate worktree, so the main checkout never switches branch:

```bash
git worktree add ../cc4a-hazards-public public
```

```bash
git -C ../cc4a-hazards-public cherry-pick <last synced main commit>..main
```

Each `main` commit becomes one `public` commit with the same message. If a pick ever conflicts, abort it and copy `main`'s files exactly as one commit:

```bash
git -C ../cc4a-hazards-public cherry-pick --abort
```

```bash
git update-ref refs/heads/public "$(git commit-tree 'main^{tree}' -p public -m 'Bring the public line up to main')"
```

Then mark the sync point with a local tag. Tags of this kind are never pushed.

```bash
git tag synced/<date> main
```

## 3. Check before anything leaves the machine

```bash
scripts/check_public_line.sh
```

It fails if any of these hold:

- `public` and `main` hold different files;
- `public` contains the private root commit;
- a commit on `public` holds a file named like the Concern table;
- a commit on `public` holds a blob listed in `.git/info/public-blocked-blobs`.

That list is kept on the maintainer's machine only. It holds every version of the Concern table and of `docs/data/daily-sources.md` from before the clean-up commit. It was made with:

```bash
git rev-list f403767^ | while read c; do git rev-parse -q --verify "$c:docs/data/daily-sources.md"; git rev-parse -q --verify "$c:src/cc4a_hazards/data/crop_temperature_concern2017.csv"; done | sort -u > .git/info/public-blocked-blobs
```

Then check what the public CI will see. Export the public line without a data root and run the checks there:

```bash
git archive public | tar -x -C /tmp/cc4a-public && cd /tmp/cc4a-public && make check && make docs
```

The script cannot spot new station values or quoted tables. Read the diff of every change before it goes out.

## 4. Push only on the word of the person you work for

The public line is pushed by URL, and no remote is added:

```bash
git push https://github.com/CC4A-SSA/cc4a-hazards.git public:main
```

A local `pre-push` hook refuses any push that contains the private root commit or a file named like the Concern table. Install it on the maintainer's machine; it is not tracked by git:

```bash
cp scripts/pre-push-guard.sh .git/hooks/pre-push && chmod +x .git/hooks/pre-push
```

To test that it refuses, push `main` to a throwaway bare repository. The push must fail with "pre-push guard: refused":

```bash
git init --bare /tmp/guard-test.git && git push /tmp/guard-test.git main
```

## 5. Changes made on GitHub

Pull requests and edits made on GitHub come back the other way:

1. Fetch them into `public` by URL.
2. Cherry-pick them onto `main`.

Never merge `public` into `main`, or `main` into `public`: that would join the two histories.
