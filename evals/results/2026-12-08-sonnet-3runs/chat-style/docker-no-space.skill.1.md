Docker has filled its disk space. Find out what is using it, then remove what you do not need.

1. Check usage: `docker system df`
2. Remove build cache: `docker builder prune`
3. Remove stopped containers, unused networks and dangling images: `docker system prune`
4. If that is not enough, remove every image not used by a container: `docker system prune -a`

Warnings: `docker system prune -a` deletes all unused images, so the next build will pull them again. Adding `--volumes` also deletes unused volumes, and any database data in them is lost. Do not add it unless you are sure.

If you use Docker Desktop, the virtual disk has a size limit. After pruning, you may need to raise it under Settings, Resources. If the error comes from a Linux host, run `df -h /var/lib/docker` to see whether that partition is full.

Does `docker system df` show a large build cache, images or volumes?
