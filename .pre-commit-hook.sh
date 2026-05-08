#!/bin/bash
# Pre-commit hook for ruff code quality checks

# Run ruff check on staged files
ruff check --fix .

echo "Ruff check complete. If there were issues, they have been auto-fixed."
echo "Please review any changes and re-commit if appropriate."