
#!/usr/bin/env bash

# Script to be run from project root.
# Example: bash show_structure.sh

OUTPUT="project_structure.txt"

echo "Project root: $(pwd)" > "$OUTPUT"
echo "Generated: $(date)" >> "$OUTPUT"
echo "" >> "$OUTPUT"
echo "=== PROJECT DIRECTORY STRUCTURE ===" >> "$OUTPUT"
echo "" >> "$OUTPUT"

find . \
  \( -type d \( \
      -name ".git" \
      -o -name ".venv" \
      -o -name "venv" \
      -o -name "node_modules" \
      -o -name "__pycache__" \
      -o -name ".pytest_cache" \
      -o -name ".mypy_cache" \
      -o -name ".ruff_cache" \
      -o -name "dist" \
      -o -name "build" \
      -o -name "coverage" \
      -o -name ".idea" \
      -o -name ".vscode" \
    \) -prune \) \
  -o \
  \( -type f -print \) \
  | sort >> "$OUTPUT"

echo "" >> "$OUTPUT"
echo "=== DIRECTORY COUNTS ===" >> "$OUTPUT"
echo "Files: $(find . \
  \( -type d \( -name ".git" -o -name ".venv" -o -name "node_modules" \
  -o -name "__pycache__" -o -name "dist" -o -name "build" \) -prune \) \
  -o -type f -print | wc -l | tr -d ' ')" >> "$OUTPUT"

echo "Directory report saved to: $OUTPUT"