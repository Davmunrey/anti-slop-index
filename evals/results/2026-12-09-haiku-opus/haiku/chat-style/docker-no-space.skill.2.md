Docker has run out of disk space. Check what uses it, then free space.

1. Run `docker system df` to see how much space images, containers, volumes and build cache use.
2. Run `docker builder prune` to remove unused build cache.
3. Run `docker system prune` to remove stopped containers, unused networks and dangling images.
4. If the build still fails, run `df -h` to check the host disk. If the host is full, free space on it.
5. If Docker's own disk image is too small, raise its disk image size in Docker Desktop's settings.

Do not add `--volumes` to the prune command until you have checked `docker volume ls`. It deletes data in unused volumes, and that cannot be undone.

Adding `-a` removes every image that no container uses, so you may have to pull some images again.
