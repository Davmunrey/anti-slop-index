Docker has used up its disk space. Find out what is using it, then remove what you do not need.

1. Run `docker system df` to see the space used by images, containers, volumes and build cache.
2. Run `docker builder prune` to remove the build cache. It can take a large share of the space.
3. Run `docker image prune -a` to remove images that no container uses. Check the list first if you rely on any of them.
4. Run `docker system prune` to remove stopped containers and unused networks. It asks before it deletes anything. Add `--volumes` only if you are sure the unused volumes hold no data you need.
5. Retry the build.

If the disk is still full, check the host disk with `df -h`. On Docker Desktop, the disk image size can be raised in its settings.
