Run `docker system df` to see what is using the space, then `docker system prune` to clear it.

1. `docker system df` shows space used by images, containers, volumes and build cache.
2. `docker builder prune` clears the build cache, which is usually the largest part after repeated builds.
3. `docker system prune` removes stopped containers, unused networks, dangling images and unused build cache. It asks for confirmation.
4. Retry the build.

Warnings: `docker system prune -a` also removes every image not used by a container, so you will re-download them. Adding `--volumes` deletes unused volumes, and any data in them (such as local databases) is lost.

If the space does not come back, the host disk may be full (`df -h`). On Docker Desktop, the virtual disk has its own size limit, which you can raise in Settings under Resources.
