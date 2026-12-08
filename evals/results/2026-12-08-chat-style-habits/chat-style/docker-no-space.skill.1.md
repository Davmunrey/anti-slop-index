Run `docker system df` to see what is using the space, then remove what you do not need.

1. Remove dangling images, stopped containers and unused networks, and clear the build cache: `docker system prune`, then `docker builder prune`. Both ask for confirmation. Neither touches running containers or volumes.
2. Run your build again.
3. If it still fails, add `-a` to `docker system prune`. That also deletes every image not used by a container, so later builds must re-download them.

Do not add `--volumes` unless you are sure no volume holds data you want. It deletes the data in unused volumes permanently.

If `docker system df` shows little usage, the limit is elsewhere. On Docker Desktop, raise the disk image size under Settings > Resources. On Linux, run `df -h` and check the filesystem that holds /var/lib/docker.
