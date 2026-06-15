# archive-prune

archive-prune deletes archive files that are older than a cutoff while always
keeping the newest few copies. It is a small Python tool with no third-party
dependencies, handy for nightly backup folders such as ssh config snapshots.

## Quick start

```sh
git clone https://github.com/icewarty/archive-prune
cd archive-prune
python -m archive_prune ./old --older-than 30d --keep 3 --dry-run
```

Drop `--dry-run` once the printed plan looks right.

## Flags

| Flag | Default | What it does |
| --- | --- | --- |
| `root` | required | Folder that holds the archives |
| `--older-than` | `30d` | Minimum age before deletion (`s`, `m`, `h`, `d`, `w`) |
| `--keep` | `3` | Newest files that are never touched |
| `--pattern` | `*.tar.gz` | Glob used to find archives |
| `--dry-run` | off | Print the plan and delete nothing |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Plan finished, with or without deletions |
| `1` | The root folder is missing or not a directory |
| `2` | Bad age string or a negative `--keep` value |

## Sample session

```text
$ python -m archive_prune ./old --older-than 30d --keep 3 --dry-run
would remove ssh-configs-2024-11-02.tar.gz (12.4 KiB)
dry run: 1 of 5 archives would be removed
$ python -m archive_prune ./old --older-than 30d --keep 3
removed ssh-configs-2024-11-02.tar.gz (12.4 KiB)
1 of 5 archives removed
```

## How the plan is built

Files are sorted by modification time, newest first. The first `--keep` files
are always kept, and the rest are deleted only once their age reaches the
cutoff. Younger files stay put, so running the tool twice in a row is safe.

## Tests

```sh
python -m unittest discover -s tests -v
```
