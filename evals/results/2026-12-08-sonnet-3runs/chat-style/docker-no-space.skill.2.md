Docker has filled its disk. Check what is using the space with:

`docker system df`

Then reclaim it:

1. Remove stopped containers, unused networks, dangling images and build cache: `docker system prune`
2. If that is not enough, also remove every image not used by a container: `docker system prune -a`
3. Clear the build cache alone: `docker builder prune`

Warning: `prune -a` deletes all unused images, so the next build must pull or rebuild them. Add `--volumes` only if you are sure, because it deletes unused volumes and any data in them, such as local databases. Check with `docker volume ls` first.

If `docker system df` shows little used, the host disk itself is full (check with `df -h`), or on Docker Desktop the virtual disk limit is reached. In that case raise the disk image size under Settings > Resources.
