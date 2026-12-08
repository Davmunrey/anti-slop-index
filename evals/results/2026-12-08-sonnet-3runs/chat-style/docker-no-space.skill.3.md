Free disk space used by Docker, then rebuild.

1. See what is using space: `docker system df`
2. Remove unused data: `docker system prune`
   This deletes stopped containers, unused networks, dangling images and the dangling build cache. Check `docker ps -a` first if you want to keep any stopped container.
3. If that is not enough: `docker builder prune` for the build cache, or `docker system prune -a` to also remove every image not used by a container. The `-a` option means the next build must pull and rebuild everything. Add `--volumes` only if you are sure you do not need the data in unused volumes, because that data cannot be recovered.
4. Rebuild.

If the error remains, the host disk itself may be full, or Docker Desktop's virtual disk may be at its size limit. Check with `df -h`, and on Docker Desktop raise the disk image size in Settings, under Resources.
