Free disk space used by Docker, then rebuild.

1. See what is using space: `docker system df`
2. Remove build cache: `docker builder prune`
3. Remove stopped containers, unused networks and dangling images: `docker system prune`
4. If it still fails, remove all unused images: `docker system prune -a`

Warning: `-a` deletes every image not used by a container, so the next pull or build will download them again. Volumes are not removed unless you add `--volumes`, and you should not add it if a volume holds database data you need.

If the space is still not freed, the host disk may be full rather than Docker's storage. Check with `df -h`. On Docker Desktop, the virtual disk size limit is set in Settings, under Resources.
