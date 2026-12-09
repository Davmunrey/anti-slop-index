"No space left on device" during a build usually means Docker's storage is full. Here is how to find and free the space.

1. Check what Docker is using:

   ```
   docker system df
   ```

2. Check the disk on your host machine:

   ```
   df -h
   ```

3. Remove build cache and unused data. This is safe for most projects, but it deletes cached layers, so the next build will be slower:

   ```
   docker builder prune
   docker system prune
   ```

   `docker system prune` removes stopped containers, unused networks and dangling images. Add `-a` only if you also want to remove every image that no container uses.

4. If you use Docker Desktop, check the disk image size in Settings (Resources or Disk). Increase it if it is near its limit.

5. To stop the build from filling the disk again, add a `.dockerignore` file so large folders such as `node_modules`, `.git` and build output are not sent to the build. Also use multi-stage builds so the final image does not keep build tools and caches.
