Free disk space used by Docker, then rebuild.

1. Check what is using space: `docker system df`
2. Remove stopped containers, unused networks, dangling images and build cache: `docker system prune`
3. If that is not enough, also remove the build cache and all images not used by a container: `docker builder prune -a` and `docker image prune -a`
4. Rebuild.

Warning: `docker image prune -a` deletes every image no container uses, so you will need to pull or rebuild them later. Do not add `--volumes` to the prune command unless you are sure, because it deletes unused volumes, which can hold database data.

If space is still short after pruning, the disk that holds Docker's data is simply full. Check it with `df -h`. On Docker Desktop, the virtual disk size limit is set in Settings under Resources.
