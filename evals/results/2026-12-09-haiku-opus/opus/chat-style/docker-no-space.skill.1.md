Free the space Docker is holding, starting with the build cache:

```
docker system df          # show what is using space
docker builder prune      # remove the build cache
docker image prune        # remove dangling images
```

If that is not enough, `docker system prune -a` removes all stopped containers, unused networks, the build cache and every image not used by a container. Images you still need will be pulled or rebuilt next time. Adding `--volumes` also deletes unused volumes and any database or other data stored in them, so check `docker volume ls` before you use it.

If the build still runs out of space:

- Check the host disk with `df -h`. On Linux, Docker keeps its data in `/var/lib/docker` by default, so that partition is the one that has to have room.
- On Docker Desktop (Mac or Windows), Docker runs inside a virtual disk with its own size limit. Raise the limit under Settings > Resources, or prune as above.
- If the build itself writes large files, fix the Dockerfile: delete downloads and temporary files in the same `RUN` step that creates them, and add a `.dockerignore` so the build context leaves out `.git`, `node_modules` and data files.
