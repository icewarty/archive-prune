# archive-prune

Small Python tool that removes archive files older than a cutoff while keeping
the newest copies.

python -m archive_prune ./old --older-than 30d --keep 3 --dry-run
