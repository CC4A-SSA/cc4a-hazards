# Rerun or rebuild a stage

## Run it again

```bash
uv run cc4a-hazards dekads runs/kenya.yaml
```

If the output for these settings is already there, the command prints `up to date` and the path, and does nothing else.

## Change a setting

Edit the run file and run the stage again. Only the stages that use the setting are rebuilt. For example, a new temperature ladder rebuilds `dekads` from the daily copy on disk, and `acquire` stays as it is. The table in [run settings](../reference/run-settings.md) says which setting rebuilds what.

The output for the old settings stays on disk under its own key. Remove it by hand when you no longer need it:

```bash
ls $CC4A_HAZARDS_DATA/kenya/dekads/
```

## Force a rebuild

```bash
uv run cc4a-hazards dekads runs/kenya.yaml --force
```

Use this after changing the code of a stage without raising its version number, or if you suspect an output. The old output is replaced only once the new one is complete.

## After a failure

A stage that fails, or is stopped, leaves nothing at the final path. Run it again. `acquire` carries on from the days it had already copied.

If the stage says a lock file exists and nothing is running, a build was killed before it could clean up. Delete the file it names and run again. A check failure (exit status 4) prints which check failed and on which day: the data is the problem, and running again will give the same answer.

## Use newer source data

A run reads its sources at a pinned commit, so new data upstream changes nothing until you change the pin. Find the dataset's latest commit on its Hugging Face page, put the full 40-character hash in `revision`, and run `acquire` again.
