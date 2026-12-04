# Task runner: https://github.com/casey/just

# List all the justfile recipes.
help:
    just --list --list-prefix 'just '

# Install the dependencies.
install:
    uv sync --dev

# Lint the code with Ruff.
lint:
    uv run ruff format --check .
    uv run ruff check .

# Format the code with Ruff.
format:
    uv run ruff check . --fix
    uv run ruff format .

# Run tests with pytest.
test *args:
    uv run pytest {{ args }}

# Run the test project at http://localhost:8000/admin/ (admin / admin) to try the package.
demo:
    uv run ./testmanage.py migrate
    DJANGO_SUPERUSER_PASSWORD=admin uv run ./testmanage.py createsuperuser --noinput --username admin --email admin@example.com || true
    uv run ./testmanage.py update_block_index
    uv run ./testmanage.py runserver

# Extract messages for translation, e.g. `just makemessages -l es`.
makemessages *args:
    cd src/wagtail_command_palette && uv run ../../testmanage.py makemessages {{ if args != "" { args } else { "--all" } }}

# Compile the translations.
compilemessages:
    cd src/wagtail_command_palette && uv run ../../testmanage.py compilemessages
