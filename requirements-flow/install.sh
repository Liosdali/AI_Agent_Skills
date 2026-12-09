#!/bin/sh
# Installs the requirements flow into a Git repo. Never overwrites existing files.

set -u
PATH="/usr/bin:/bin:$PATH"
LC_ALL=C
export PATH LC_ALL

usage() {
  cat <<'USAGE'
Usage:
  sh install.sh <repo-path> [options]

Required:
  <repo-path>               Git repo to install into (a requirements repo or a code repo)

Options:
  --req-root <dir>          Folder for the requirements, relative to the repo root (default: .)
  --owner <team>            GitHub user or team for CODEOWNERS. Example: @org/requirements
  --host github|other       Git host (default: github). With "other" (Bitbucket, GitLab, Gitea, ...) the
                            .github/ files are not copied; you add the check to your own pipeline
  --lang tr|en              Language for the smell checks (default: en)
  --agents-skills           Also copy the req-* skills to .agents/skills/ for teammates on other agent tools
                            (Claude Code does not read that folder; it costs nothing there)
  -h, --help                Shows this help
USAGE
}

fail() {
  echo "Error: $1" >&2
  exit 1
}

TARGET=""
REQ_ROOT="."
OWNER=""
LANG_CODE="en"
HOST="github"
AGENTS_SKILLS=0

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --agents-skills) AGENTS_SKILLS=1; shift ;;
    --req-root|--owner|--lang|--host)
      [ $# -ge 2 ] || fail "$1 needs a value."
      case "$1" in
        --req-root) REQ_ROOT=$2 ;;
        --owner) OWNER=$2 ;;
        --lang) LANG_CODE=$2 ;;
        --host) HOST=$2 ;;
      esac
      shift 2
      ;;
    -*) fail "Unknown option: $1" ;;
    *)
      [ -z "$TARGET" ] || fail "Only one repo path can be given."
      TARGET=$1
      shift
      ;;
  esac
done

if [ -z "$TARGET" ]; then
  usage >&2
  exit 1
fi

KIT_DIR=$(cd "$(dirname "$0")" && pwd) || exit 1
TEMPLATE="$KIT_DIR/template"
[ -d "$TEMPLATE" ] || fail "Template folder not found: $TEMPLATE"
command -v git > /dev/null 2>&1 || fail "Git not found."
[ -d "$TARGET" ] || fail "Repo folder not found: $TARGET"
ROOT=$(git -C "$TARGET" rev-parse --show-toplevel 2> /dev/null) ||
  fail "$TARGET is not a Git repository. Run git init in the folder first."

REQ_ROOT=$(printf '%s' "$REQ_ROOT" | tr '\\' '/')
REQ_ROOT=${REQ_ROOT%/}
REQ_ROOT=${REQ_ROOT#./}
[ -n "$REQ_ROOT" ] || REQ_ROOT="."
case "$REQ_ROOT" in
  /*|*:*|..|../*|*/../*|*/..) fail "--req-root must be relative to the repo root: $REQ_ROOT" ;;
esac

case "$LANG_CODE" in
  tr|en) ;;
  *) fail "--lang must be tr or en: $LANG_CODE" ;;
esac

case "$HOST" in
  github|other) ;;
  *) fail "--host must be github or other: $HOST" ;;
esac

case "$OWNER" in
  ""|@*) ;;
  *) OWNER="@$OWNER" ;;
esac

NL='
'
ADDED=""
UPDATED=""
KEPT=""
TODO=""

add_todo() {
  TODO="$TODO  - $1$NL"
}

# Copies template file $1 to $2 (default: same path) and returns 0 if it does not exist.
# $3 overrides the source path. Otherwise leaves it alone and returns 1.
copy_new() {
  dest=${2:-$1}
  if [ -e "$ROOT/$dest" ]; then
    KEPT="$KEPT  - $dest$NL"
    return 1
  fi
  mkdir -p "$ROOT/$(dirname "$dest")" && cp "${3:-$TEMPLATE/$1}" "$ROOT/$dest" || fail "Could not copy: $dest"
  ADDED="$ADDED  - $dest$NL"
  return 0
}

escape_sed() {
  printf '%s' "$1" | sed 's/[\\&|]/\\&/g'
}

replace_in_file() {
  temp=$(mktemp) || fail "Could not create a temporary file."
  sed "$2" "$ROOT/$1" > "$temp" && cat "$temp" > "$ROOT/$1" || fail "Could not update: $1"
  rm -f "$temp"
}

append_line() {
  if [ -s "$1" ] && [ -n "$(tail -c 1 "$1")" ]; then
    echo >> "$1"
  fi
  printf '%s\n' "$2" >> "$1"
}

# Files with their own merge logic below; the loop skips them.
for file in $(cd "$TEMPLATE" && find . -type f -not -path '*/__pycache__/*' | sed 's|^\./||' | sort); do
  case "$file" in
    CLAUDE.md|.gitattributes) continue ;;
    .github/*)
      [ "$HOST" = github ] || continue
      dest="$file" ;;
    req.config|team.md|glossary.md|smells-*.txt|absolutes-*.txt|templates/*|inbox/*|refine/*|reqs/*|reports/*|decisions/*|releases/*)
      dest="$file"
      [ "$REQ_ROOT" = "." ] || dest="$REQ_ROOT/$file"
      ;;
    *) dest="$file" ;;
  esac
  if ! copy_new "$file" "$dest"; then
    if [ "$file" = tools/req.py ] && ! grep -qF "\"REQ_ROOT\", \"$REQ_ROOT\"" "$ROOT/$dest"; then
      add_todo "tools/req.py already existed and its REQ_ROOT is not \"$REQ_ROOT\". Set the default in the line REQ_ROOT = os.environ.get(\"REQ_ROOT\", ...) to \"$REQ_ROOT\"."
    fi
    continue
  fi
  case "$file" in
    tools/req.py)
      [ "$REQ_ROOT" = "." ] ||
        replace_in_file "$dest" "s|\"REQ_ROOT\", \".\"|\"REQ_ROOT\", \"$(escape_sed "$REQ_ROOT")\"|" ;;
    req.config)
      replace_in_file "$dest" "s|^lang: en|lang: $LANG_CODE|" ;;
    AGENTS.md)
      [ "$REQ_ROOT" = "." ] ||
        replace_in_file "$dest" 's|^Requirements root: `\.`|Requirements root: `'"$(escape_sed "$REQ_ROOT")"'`|' ;;
    .github/CODEOWNERS)
      [ "$REQ_ROOT" = "." ] ||
        replace_in_file "$dest" "s|^\* @YOUR_TEAM|/$(escape_sed "$REQ_ROOT")/ @YOUR_TEAM|"
      if [ -n "$OWNER" ]; then
        replace_in_file "$dest" "/^# Replace @YOUR_TEAM/d"
        replace_in_file "$dest" "s|@YOUR_TEAM|$(escape_sed "$OWNER")|g"
      fi ;;
    tools/req.sh) chmod +x "$ROOT/$dest" ;;
    .githooks/pre-commit)
      chmod +x "$ROOT/$dest"
      git -C "$ROOT" add --chmod=+x -- .githooks/pre-commit 2> /dev/null ||
        add_todo "Add .githooks/pre-commit as executable: git add --chmod=+x .githooks/pre-commit" ;;
  esac
done

if [ "$AGENTS_SKILLS" -eq 1 ]; then
  for name in req-flow req-write req-check req-gaps req-compare req-decide req-compile req-implement req-verify; do
    [ -d "$KIT_DIR/skills/$name" ] || continue
    for src in $(cd "$KIT_DIR/skills/$name" && find . -type f | sed 's|^\./||' | sort); do
      copy_new "$src" ".agents/skills/$name/$src" "$KIT_DIR/skills/$name/$src" || :
    done
  done
  # A tool without subagents does the reviews itself; it reads the reviewer's rules from the skill's folder.
  copy_new req-reviewer.md .agents/skills/req-compare/req-reviewer.md "$KIT_DIR/agents/req-reviewer.md" || :
  copy_new req-quality-reviewer.md .agents/skills/req-check/req-quality-reviewer.md \
    "$KIT_DIR/agents/req-quality-reviewer.md" || :
fi

if ! grep -q 'tools/req.sh' "$ROOT/AGENTS.md"; then
  add_todo "Add the rules from this file to the existing AGENTS.md: $TEMPLATE/AGENTS.md"
fi

if [ "$HOST" = github ] && grep -q '@YOUR_TEAM' "$ROOT/.github/CODEOWNERS"; then
  add_todo "Replace @YOUR_TEAM in .github/CODEOWNERS with your GitHub team."
fi

if [ -e "$ROOT/CLAUDE.md" ]; then
  if grep -q '@AGENTS.md' "$ROOT/CLAUDE.md"; then
    KEPT="$KEPT  - CLAUDE.md$NL"
  else
    append_line "$ROOT/CLAUDE.md" '@AGENTS.md'
    UPDATED="$UPDATED  - CLAUDE.md (added @AGENTS.md)$NL"
  fi
else
  copy_new CLAUDE.md
fi

# LF rules cover only the kit's files and the requirements folder, not the rest of a code repo.
ATTR=$(mktemp) || fail "Could not create a temporary file."
if [ "$REQ_ROOT" = "." ]; then
  cp "$TEMPLATE/.gitattributes" "$ATTR"
else
  sed "s|^\*\.md |$(escape_sed "$REQ_ROOT")/**/*.md |" "$TEMPLATE/.gitattributes" > "$ATTR"
fi || fail "Could not prepare .gitattributes."
if [ -e "$ROOT/.gitattributes" ]; then
  changed=0
  while IFS= read -r line; do
    if ! grep -qxF "$line" "$ROOT/.gitattributes"; then
      append_line "$ROOT/.gitattributes" "$line"
      changed=1
    fi
  done < "$ATTR"
  if [ "$changed" -eq 1 ]; then
    UPDATED="$UPDATED  - .gitattributes (added missing lines)$NL"
  else
    KEPT="$KEPT  - .gitattributes$NL"
  fi
else
  cp "$ATTR" "$ROOT/.gitattributes" || fail "Could not copy: .gitattributes"
  ADDED="$ADDED  - .gitattributes$NL"
fi
rm -f "$ATTR"

if ! grep -q 'req.sh' "$ROOT/.claude/settings.json"; then
  add_todo "Add the hooks and permissions sections from this file to the existing .claude/settings.json: $TEMPLATE/.claude/settings.json"
fi

CURRENT_HOOKS=$(git -C "$ROOT" config --get core.hooksPath 2> /dev/null || true)
OLD_HOOK=$(git -C "$ROOT" rev-parse --git-path hooks/pre-commit 2> /dev/null)
if [ "$CURRENT_HOOKS" = ".githooks" ]; then
  :
elif [ -n "$CURRENT_HOOKS" ]; then
  add_todo "core.hooksPath was left unchanged because it is $CURRENT_HOOKS. Add this line to the pre-commit hook in that folder: sh tools/req.sh check"
elif (cd "$ROOT" && [ -e "$OLD_HOOK" ]); then
  add_todo "core.hooksPath was not set so the existing $OLD_HOOK hook keeps working. Add this line to that hook: sh tools/req.sh check"
else
  git -C "$ROOT" config core.hooksPath .githooks || fail "Could not set core.hooksPath."
fi

# req.py finds its files from its own location, but git commands need the repo as the working folder.
CHECK_OUTPUT=$(cd "$ROOT" && sh "$ROOT/tools/req.sh" check 2>&1)
CHECK_CODE=$?

TEAM_FILE=team.md
[ "$REQ_ROOT" = "." ] || TEAM_FILE="$REQ_ROOT/team.md"
add_todo "Add the team members to $TEAM_FILE"
add_todo "Review the files, commit and push."
if [ "$HOST" = github ]; then
  add_todo "Turn on branch protection on GitHub: require the Requirements check and one approval."
else
  add_todo "Make your Git host's pipeline run this on every pull request, with full history fetched: sh tools/req.sh check --base origin/<target branch>"
  add_todo "On the Git host, block the merge while that check fails and require one approval. See \"Other Git hosts\" in the kit's README."
fi
add_todo "Each team member runs this once in their copy: git config core.hooksPath .githooks"
add_todo "Each machine needs Python 3.8 or newer."

echo "Repo: $ROOT"
[ -n "$ADDED" ] && printf '\nAdded:\n%s' "$ADDED"
[ -n "$UPDATED" ] && printf '\nUpdated:\n%s' "$UPDATED"
[ -n "$KEPT" ] && printf '\nLeft alone because they already exist:\n%s' "$KEPT"
printf '\nCheck:\n%s\n' "$CHECK_OUTPUT"
printf '\nRemaining steps:\n%s' "$TODO"

if [ "$CHECK_CODE" -ne 0 ]; then
  echo
  echo "The flow is installed, but the requirements check failed. Review the result above."
  exit "$CHECK_CODE"
fi
exit 0
