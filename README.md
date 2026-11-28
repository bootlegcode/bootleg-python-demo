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

You’ll need a test cluster, `kubectl`, and a Bootleg project ID and token. [The manifest](manifests/deployment.yaml) defines a single-replica Deployment; it doesn’t expose a public service. Use a release containing this manifest’s hosted defaults and updated homepage (**newer than v0.1.1**). Until one is published, build this checkout, push it to a registry your cluster can pull from, and use that image in your private copy below.

1. Confirm your context and create a **new, disposable** namespace. Stop if the name already exists.

   ```sh
   kubectl config current-context
   kubectl create namespace bootleg-demo-tour
   ```

2. Make a private copy **outside the repository**. Edit the two values under the container’s `env` list: `BOOTLEG_PROJECT_ID` and `BOOTLEG_PROJECT_TOKEN`. These are plain environment values: anyone who can read the Deployment, ReplicaSet, or Pod can see the token. Use a disposable demo token and don’t commit or share the populated manifest.

   ```sh
   manifest=$(mktemp)
   cp manifests/deployment.yaml "$manifest"
   "${EDITOR:-vi}" "$manifest"
   kubectl -n bootleg-demo-tour apply --server-side -f "$manifest" && rm "$manifest"
   ```

3. Wait for the app, then open a tunnel:

   ```sh
   kubectl -n bootleg-demo-tour rollout status deployment/dispatch
   kubectl -n bootleg-demo-tour port-forward deployment/dispatch 8000:8000
   ```

   Open <http://localhost:8000> (stop local Compose first if it’s using that port). Then open your Bootleg project and look for the pod name in its online instance list. **A working homepage confirms the app is up, not that registration succeeded.** If the pod is missing from Bootleg, check `kubectl -n bootleg-demo-tour logs deployment/dispatch`, its credentials, and cluster egress. To rotate the token, update the env value in a private copy and reapply it; Kubernetes will roll out a replacement pod.

4. From another terminal, change the message in the running pod and refresh the page:

   ```sh
   printf '%s\n' 'Dispatch from Kubernetes!' | kubectl -n bootleg-demo-tour exec -i deployment/dispatch -- sh -c 'cat > /app/config/message.txt'
   ```

   This edit uses `kubectl`, not Bootleg file sync. It lasts until the container is replaced. When finished, stop the tunnel and delete **only the namespace you created**: `kubectl delete namespace bootleg-demo-tour`. Revoke the token if you issued it just for this tour.

## Develop and release

- **App:** Python 3.13+, FastAPI, Jinja2, and Uvicorn. Run `uv run --locked uvicorn main:app --reload` or `uv run --locked pytest -q`. Set `MESSAGE_FILE` to read a different message file.
- **Styles:** Tailwind CSS and the SVG brand assets are served locally. After changing utility classes or `styles.css`, run `npm ci && npx tailwindcss -i styles.css -o static/site.css --minify`, then `just rebuild` to see the result in Compose.
- **Release:** From a clean `main` matching `origin/main`, with `just`, `vinnie`, `python3`, and `uv` installed, run `just release` (patch), `just release minor`, or `just release major`. This updates the Python project version and lockfile and atomically pushes the release commit and tag.
- **CI and images:** GitHub Actions tests pull requests and `main`. A new `vX.Y.Z` tag reruns the checks before publishing `ghcr.io/bootlegcode/bootleg-python-demo:vX.Y.Z` and `:latest` for Linux AMD64 and ARM64. The manifest uses `:latest` for convenience; pin a release tag or digest for repeatable tests.
