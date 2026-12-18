# Bootleg Python Demo · Dispatch board

See an ordinary Python web app run with [BootlegCode](https://bootlegcode.com). The Dispatch Board gives you something visible to change: edit one line of configuration and the next page load shows your message. In Kubernetes, the same app runs under Bootleg’s **Smuggler** entrypoint, so you can also see its running container in your Bootleg project. These are two different observations: the page reads its local file; Bootleg reports container presence. Neither requires a special FastAPI integration.

## Try it locally (no account required)

From this checkout, run `docker compose up --build` and open <http://localhost:8000>. Edit `config/message.txt` on your laptop and refresh. Compose mounts the directory, and the app reads the message on each request. No restart needed. For template, image, or code changes, run `just rebuild` instead. Stop with `docker compose down`.

On the homepage you’ll find the Bootleg logo, the current dispatch, and three links:

| Link | Route | What you get |
| --- | --- | --- |
| API Documentation | `/docs` | Interactive FastAPI documentation |
| UTC clock | `/api/time` | One instant as ISO 8601, HTTP date, Unix seconds, `american_date` (MM/DD/YYYY), and `everyone_else_date` (DD/MM/YYYY) |
| Roll 1–100 | `/api/random` | A random integer from 1 through 100, inclusive |

## See your pod in Bootleg

You’ll need a test cluster, `kubectl`, and a Bootleg project ID and token. [The manifest](manifests/deployment.yaml) targets `https://api.bootlegcode.com` and defines a single-replica Deployment, with no Service or Ingress. It pins demo `v0.1.2`, which bundles Smuggler `v0.1.4`. The default deployment reports presence only. To demonstrate `bootleg sync`, use the Kubernetes sync instructions below.

1. Confirm your context and create a **new, disposable** namespace. Stop if the name already exists.

   ```sh
   kubectl config current-context
   kubectl create namespace bootleg-demo-tour
   ```

2. Use a disposable Bootleg project. If you don’t already have its credentials, use the [Bootleg CLI](https://github.com/bootlegcode/bootleg-cli) to create it. Approve the CLI login in your browser and choose an org ID from the list.

   ```sh
   export BOOTLEG_API_URL=https://api.bootlegcode.com
   bootleg login
   bootleg orgs list
   token_dir=$(mktemp -d)
   bootleg projects create bootleg-python-demo --org-id org_REPLACE_ME \
     --token-file "$token_dir/project-token"
   ```

   Use the project ID printed by the CLI. Create the Secret directly from the owner-only token file, not from a token pasted into a command or written into YAML. If you already have a raw token file, use its path instead and skip project creation.

   ```sh
   project_id=project_REPLACE_ME
   kubectl -n bootleg-demo-tour create secret generic bootleg-project \
     --from-literal=BOOTLEG_PROJECT_ID="$project_id" \
     --from-file=BOOTLEG_PROJECT_TOKEN="$token_dir/project-token" && \
     rm "$token_dir/project-token" && rmdir "$token_dir"
   kubectl -n bootleg-demo-tour apply --server-side -f manifests/deployment.yaml
   ```

   The Deployment references the Secret; cluster users with Secret access or workload exec access can still read the credentials.

3. Wait for the app, then open a tunnel:

   ```sh
   kubectl -n bootleg-demo-tour rollout status deployment/dispatch --timeout=120s
   kubectl -n bootleg-demo-tour port-forward deployment/dispatch 18000:8000
   ```

   Open <http://localhost:18000>. In another terminal, run `bootleg instances list --api-url https://api.bootlegcode.com --project-id "$project_id" --watch` (set `project_id` there too), or open your Bootleg project in the browser. Look for the pod name in the online instance list. **A working homepage confirms the app is up, not that registration succeeded.** If the pod is missing from Bootleg, check `kubectl -n bootleg-demo-tour logs deployment/dispatch`, its credentials, and cluster egress. After rotating the token and updating the Kubernetes Secret, run `kubectl -n bootleg-demo-tour rollout restart deployment/dispatch` so the new pod picks up the change. Restart the port-forward if its pod is replaced.

4. From another terminal, change the message in the running pod and refresh the page:

   ```sh
   printf '%s\n' 'Dispatch from Kubernetes!' | kubectl -n bootleg-demo-tour exec -i deployment/dispatch -- sh -c 'cat > /app/config/message.txt'
   ```

   This edit uses `kubectl`, not Bootleg file sync. It lasts until the container is replaced. When finished, stop the tunnel and delete **only the namespace you created**: `kubectl delete namespace bootleg-demo-tour`. Revoke the token if you issued it just for this tour.

## Try repository sync with Docker

The published Deployment above is presence-only. For live sync, use a compatible `bootleg` CLI, a single compatible web replica, and a disposable project with encryption disabled. Build this demo from a **clean** checkout before editing any files:

```sh
test -z "$(git status --porcelain)" && docker build -t bootleg-dispatch-sync \
  --build-arg BOOTLEG_BUILD_COMMIT="$(git rev-parse HEAD)" \
  --build-arg BOOTLEG_BUILD_DIRTY=false .
```

Set `BOOTLEG_API_URL` to that relay's HTTPS origin and export `BOOTLEG_PROJECT_ID` and `BOOTLEG_PROJECT_TOKEN` from your disposable project's credentials. Use an app-only tmpfs workspace; the image's dependencies remain under `/app/.venv`.

```sh
docker run --rm --name bootleg-dispatch-sync -p 127.0.0.1:18000:8000 \
  --tmpfs /workspace:rw,uid=10001,gid=10001,mode=0700 \
  --env BOOTLEG_API_URL --env BOOTLEG_PROJECT_ID --env BOOTLEG_PROJECT_TOKEN \
  --env BOOTLEG_SYNC_ENABLED=true --env BOOTLEG_SYNC_ROOT=/workspace \
  --entrypoint /bin/sh bootleg-dispatch-sync -ec '
    cp -R /app/main.py /app/templates /app/static /app/config /workspace/
    cd /workspace
    exec smuggler -- /app/.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
  '
```

From the same Git checkout, use `bootleg login` and `bootleg config` to select that project. Edit `config/message.txt`, run `bootleg sync`, then refresh <http://localhost:18000>. Repeat with another edit, or restore the file and sync again to see the original message. The app reads that file on each request; the apply does not restart Python. Stop the container and revoke the demo token when done.

## Try repository sync in Kubernetes

The published image is stamped with its Git commit. Use the matching checkout (`v0.1.2`), Bootleg CLI v0.1.5 or newer, and a disposable project with encryption disabled. The patch reuses the `bootleg-project` Secret and enables sync only inside a temporary workspace. There is no public endpoint.

```sh
kubectl patch --local -f manifests/deployment.yaml --patch-file manifests/sync-patch.yaml -o yaml |
  kubectl -n bootleg-demo-tour apply --server-side -f -
kubectl -n bootleg-demo-tour rollout status deployment/dispatch --timeout=120s
kubectl -n bootleg-demo-tour port-forward deployment/dispatch 18000:8000
```

Use a clean standalone Git checkout at the reported build commit for the first test, so the only pending change is `config/message.txt`. Repository sync does not support linked Git worktrees or clones using shared object stores. Use a repository-sync-capable CLI (`bootleg sync --help` should not require a change manifest). Confirm the project is selected, edit the message, run `bootleg sync`, check for an `applied` receipt, and refresh <http://localhost:18000>. Restoring the file locally and syncing again restores the built message. A container restart resets the temporary workspace to the built image.

## Develop and release

- **App:** Python 3.13+, FastAPI, Jinja2, and Uvicorn. Run `uv run --locked uvicorn main:app --reload` or `uv run --locked pytest -q`. Set `MESSAGE_FILE` to read a different message file.
- **Styles:** Tailwind CSS and the SVG brand assets are served locally. After changing utility classes or `styles.css`, run `npm ci && npx tailwindcss -i styles.css -o static/site.css --minify`, then `just rebuild` to see the result in Compose.
- **Release:** From a clean `main` matching `origin/main`, with `just`, `vinnie`, `python3`, and `uv` installed, run `just release` (patch), `just release minor`, or `just release major`. This updates the Python project version and lockfile and atomically pushes the release commit and tag.
- **CI and images:** GitHub Actions tests pull requests and `main`. A new `vX.Y.Z` tag reruns the checks before publishing `ghcr.io/bootlegcode/bootleg-python-demo:vX.Y.Z` and `:latest` for Linux AMD64 and ARM64. Update the manifest’s pinned image tag when you want to test a newer release.
