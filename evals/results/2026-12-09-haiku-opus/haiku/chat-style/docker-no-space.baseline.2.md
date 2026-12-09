Docker has filled its disk. Start by seeing what is using the space:

```
docker system df
```

Then free space:

1. Remove the build cache, which is often the largest part: `docker builder prune`
2. Remove unused images and stopped containers: `docker system prune`. Add `-a` to remove all unused images, not only dangling ones. Add `--volumes` only if you are sure you do not need the unused volumes, because they may hold data.
3. If it still fails, check the host disk with `df -h`. On Docker Desktop, you can also raise the disk image size in the settings, or reset it.

Then run the build again.
