# Set the default environment to lite. Pass `env=production` or `env=local` to override.
env := "lite"
compose_file := if env == "production" { "docker-compose.production.yml" } else if env == "local" { "docker-compose.local.yml" } else { "docker-compose.lite.yml" }

## Just does not yet manage signals for subprocesses reliably, which can lead to unexpected behavior.
## Exercise caution before expanding its usage in production environments.
## For more information, see https://github.com/casey/just/issues/2473 .


# Default command to list all available commands.
default:
    @just --list

# setup: Initialize the local development environment using uv.
setup:
    @echo "Synchronizing local environment with uv..."
    @uv sync

# build: Build python image.
build *args:
    @echo "Building python image for {{env}} environment..."
    @docker compose -f {{compose_file}} build --no-cache {{args}}

# up: Start up containers.
up *args:
    @echo "Starting up {{env}} containers..."
    @docker compose -f {{compose_file}} up -d --remove-orphans {{args}}

# down: Stop containers.
down:
    @echo "Stopping {{env}} containers..."
    @docker compose -f {{compose_file}} down

# prune: Remove containers and their volumes.
prune *args:
    @echo "Killing containers and removing volumes for {{env}}..."
    @docker compose -f {{compose_file}} down -v {{args}}

# logs: View container logs
logs *args:
    @docker compose -f {{compose_file}} logs -f {{args}}

# manage: Executes `manage.py` command.
manage +args:
    @docker compose -f {{compose_file}} run --rm django uv run python ./manage.py {{args}}

# makemigrations: Generate database migrations
makemigrations *args:
    @docker compose -f {{compose_file}} run --rm django uv run python ./manage.py makemigrations {{args}}

# migrate: Apply database migrations
migrate *args:
    @docker compose -f {{compose_file}} run --rm django uv run python ./manage.py migrate {{args}}

# lint: Run pre-commit hooks.
lint *args:
    @uv run pre-commit run {{if args == "" { "--all-files" } else { args }}}

# test: Run tests using pytest.
test *args:
    @docker compose -f {{compose_file}} run --rm django uv run pytest {{args}}

# typecheck: Run mypy type checking.
typecheck *args:
    @docker compose -f {{compose_file}} run --rm django uv run mypy {{if args == "" { "." } else { args }}}

# type-check: Alias for typecheck.
alias type-check := typecheck

# ci: Run all CI checks locally (lint, typecheck, tests).
ci: lint typecheck test

# test-cache: Verify tenant-aware cache invalidation logic.
test-cache:
    @docker compose -f {{compose_file}} run --rm django uv run python scratch/test_cache_logic.py
