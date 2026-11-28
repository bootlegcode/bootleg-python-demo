default:
    just --list

# Rebuild the demo image and restart the local Compose service in the background.
rebuild:
    docker compose up --build --force-recreate --detach demo

# Bump the demo version and push a release commit and tag to origin.
release part="patch":
    python3 scripts/release.py {{quote(part)}}
