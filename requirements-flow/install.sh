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
  --mode team|solo          team (default): a teammate approves each pull request and conflicts go to a vote.
                            solo: one person works alone, records the approval and decides with a one-file record
  --agents-skills           Also copy the req-* skills to .agents/skills/ for teammates on other agent tools
                            (Claude Code does not read that folder; it costs nothing there)
  --upgrade                 For a repo that has the kit already: put this kit's tools/req.py, tools/req.sh and
                            tools/reqlib/ in place of the installed ones (the requirements root stays), refresh
                            the skills copied to .agents/skills/, add the files that are new in this kit and
                            name the kit files that differ. Nothing else is overwritten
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
MODE="team"
HOST="github"
AGENTS_SKILLS=0
UPGRADE=0
HOST_GIVEN=0
ROOT_GIVEN=0

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --agents-skills) AGENTS_SKILLS=1; shift ;;
    --upgrade) UPGRADE=1; shift ;;
    --req-root|--owner|--lang|--host|--mode)
      [ $# -ge 2 ] || fail "$1 needs a value."
      case "$1" in
        --req-root) REQ_ROOT=$2; ROOT_GIVEN=1 ;;
        --owner) OWNER=$2 ;;
        --lang) LANG_CODE=$2 ;;
        --host) HOST=$2; HOST_GIVEN=1 ;;
        --mode) MODE=$2 ;;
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

# --upgrade: the repo has the kit. Its tools are replaced; the requirements root is the one they carry.
if [ "$UPGRADE" -eq 1 ]; then
  [ -f "$ROOT/tools/req.py" ] && [ -d "$ROOT/tools/reqlib" ] ||
    fail "--upgrade needs an installed kit, and $ROOT has no tools/req.py. Run install.sh without --upgrade."
  HAVE_ROOT=$(sed -n 's/^REQ_ROOT = os\.environ\.get("REQ_ROOT", "\(.*\)")$/\1/p' "$ROOT/tools/req.py" | head -n 1)
  [ -n "$HAVE_ROOT" ] ||
    fail "Could not read the requirements root from tools/req.py (the line REQ_ROOT = os.environ.get(\"REQ_ROOT\", ...))."
  if [ "$ROOT_GIVEN" -eq 1 ] && [ "$REQ_ROOT" != "$HAVE_ROOT" ]; then
    fail "--upgrade keeps the requirements root of the installed tools ($HAVE_ROOT). Leave --req-root out."
  fi
  REQ_ROOT=$HAVE_ROOT
  # Python's cache folder under tools/reqlib is not a change of the tools.
  [ -z "$(git -C "$ROOT" status --porcelain -- tools/req.py tools/req.sh tools/reqlib 2> /dev/null |
    grep -v '__pycache__')" ] ||
    fail "tools/ has uncommitted changes. Commit or discard them, then run --upgrade again."
  # A repo installed with --host other has no workflow file, and gets none now.
  if [ "$HOST_GIVEN" -eq 0 ] && [ ! -e "$ROOT/.github/workflows/requirements.yml" ]; then
    HOST=other
  fi
  # Copied skills must match the tools.
  [ -d "$ROOT/.agents/skills/req-write" ] && AGENTS_SKILLS=1
fi

case "$REQ_ROOT" in
  /*|*:*|..|../*|*/../*|*/..) fail "--req-root must be relative to the repo root: $REQ_ROOT" ;;
esac
# The value is written into tools/req.py, AGENTS.md, CODEOWNERS and .gitattributes: plain path characters only.
case "$REQ_ROOT" in
  *[!A-Za-z0-9._/-]*|-*|*//*)
    fail "--req-root may hold only letters, digits, '.', '_', '-' and '/' (no spaces or quotes): $REQ_ROOT" ;;
esac

case "$LANG_CODE" in
  tr|en) ;;
  *) fail "--lang must be tr or en: $LANG_CODE" ;;
esac

case "$MODE" in
  team|solo) ;;
  *) fail "--mode must be team or solo: $MODE" ;;
esac

case "$HOST" in
  github|other) ;;
  *) fail "--host must be github or other: $HOST" ;;
esac

case "$OWNER" in
  *[!A-Za-z0-9@._/+-]*)
    fail "--owner is one GitHub user, team or e-mail address without spaces or quotes: $OWNER" ;;
esac
case "$OWNER" in
  ""|*@*) ;;
  *) OWNER="@$OWNER" ;;
esac

KIT_VERSION=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$TEMPLATE/tools/reqlib/__init__.py")
# What was there before this run: the copy loop below never overwrites, so these need a note of their own.
HAD_HOOK=0
[ -e "$ROOT/.githooks/pre-commit" ] && HAD_HOOK=1
HAD_CODEOWNERS=0
[ -e "$ROOT/.github/CODEOWNERS" ] && HAD_CODEOWNERS=1
HAD_TOOLS=0
[ -e "$ROOT/tools/reqlib" ] && HAD_TOOLS=1
OLD_VERSION=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$ROOT/tools/reqlib/__init__.py" 2> /dev/null)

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

# --upgrade: puts this kit's copy of a kit file in place of the installed one. $1 destination, $2 source.
replace_file() {
  before=$(mktemp) || fail "Could not create a temporary file."
  had=0
  if [ -e "$ROOT/$1" ]; then
    cat "$ROOT/$1" > "$before"
    had=1
  fi
  mkdir -p "$ROOT/$(dirname "$1")" && cp "$2" "$ROOT/$1" || fail "Could not copy: $1"
  if [ "$1" = tools/req.py ] && [ "$REQ_ROOT" != "." ]; then
    replace_in_file "$1" "s|\"REQ_ROOT\", \".\"|\"REQ_ROOT\", \"$(escape_sed "$REQ_ROOT")\"|"
  fi
  if [ "$1" = tools/req.sh ]; then
    chmod +x "$ROOT/$1"
  fi
  if [ "$had" -eq 0 ]; then
    ADDED="$ADDED  - $1$NL"
  elif ! cmp -s "$before" "$ROOT/$1"; then
    UPDATED="$UPDATED  - $1$NL"
  fi
  rm -f "$before"
}

# A skill file for other agent tools: new on a first install, replaced by --upgrade.
put_skill() {
  if [ "$UPGRADE" -eq 1 ]; then
    replace_file "$2" "$3"
  else
    copy_new "$1" "$2" "$3" || :
  fi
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
    req.config|team.md|glossary.md|smells-*.txt|absolutes-*.txt|risk-topics.txt|templates/*|inbox/*|refine/*|reqs/*|reports/*|decisions/*|releases/*)
      dest="$file"
      [ "$REQ_ROOT" = "." ] || dest="$REQ_ROOT/$file"
      ;;
    *) dest="$file" ;;
  esac
  if [ "$UPGRADE" -eq 1 ]; then
    case "$file" in
      tools/req.py|tools/req.sh|tools/reqlib/*)
        replace_file "$dest" "$TEMPLATE/$file"
        continue ;;
    esac
  fi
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
      replace_in_file "$dest" "s|^lang: en|lang: $LANG_CODE|"
      replace_in_file "$dest" "s|^mode: team|mode: $MODE|" ;;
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

# A module that this kit no longer has would stay importable next to the new ones.
if [ "$UPGRADE" -eq 1 ]; then
  for old in "$ROOT"/tools/reqlib/*.py; do
    [ -e "$old" ] || continue
    name=${old##*/}
    if [ ! -e "$TEMPLATE/tools/reqlib/$name" ]; then
      rm -f "$old" || fail "Could not remove: tools/reqlib/$name"
      UPDATED="$UPDATED  - tools/reqlib/$name (removed: this kit has no such file)$NL"
    fi
  done
fi

if [ "$AGENTS_SKILLS" -eq 1 ]; then
  for name in req-flow req-write req-check req-gaps req-compare req-decide req-compile req-implement req-verify; do
    [ -d "$KIT_DIR/skills/$name" ] || continue
    for src in $(cd "$KIT_DIR/skills/$name" && find . -type f | sed 's|^\./||' | sort); do
      put_skill "$src" ".agents/skills/$name/$src" "$KIT_DIR/skills/$name/$src"
    done
  done
  # A tool without subagents does the reviews itself; it reads the reviewer's rules from the skill's folder.
  put_skill req-reviewer.md .agents/skills/req-compare/req-reviewer.md "$KIT_DIR/agents/req-reviewer.md"
  put_skill req-quality-reviewer.md .agents/skills/req-check/req-quality-reviewer.md \
    "$KIT_DIR/agents/req-quality-reviewer.md"
fi

if ! grep -q 'tools/req.sh' "$ROOT/AGENTS.md"; then
  add_todo "Add the rules from this file to the existing AGENTS.md: $TEMPLATE/AGENTS.md"
fi

if [ "$HOST" = github ] && grep -q '@YOUR_TEAM' "$ROOT/.github/CODEOWNERS"; then
  if [ "$MODE" = solo ]; then
    add_todo "Replace @YOUR_TEAM in .github/CODEOWNERS with your GitHub user name."
  else
    add_todo "Replace @YOUR_TEAM in .github/CODEOWNERS with your GitHub team."
  fi
fi

# An existing req.config was left alone, so --mode solo changed nothing in it.
CONFIG_FILE=req.config
[ "$REQ_ROOT" = "." ] || CONFIG_FILE="$REQ_ROOT/req.config"

# The guide for people, in the language that the repo's req.config names. Like every other file it is never
# overwritten, so a team can make it its own.
GUIDE_LANG=$(sed -n 's/^lang:[[:space:]]*\([a-z][a-z]\).*$/\1/p' "$ROOT/$CONFIG_FILE" 2> /dev/null | sed -n '1p')
[ -e "$KIT_DIR/docs/guide-$GUIDE_LANG.md" ] || GUIDE_LANG=$LANG_CODE
GUIDE_FILE=GUIDE.md
[ "$REQ_ROOT" = "." ] || GUIDE_FILE="$REQ_ROOT/GUIDE.md"
if [ -e "$KIT_DIR/docs/guide-$GUIDE_LANG.md" ]; then
  copy_new GUIDE.md "$GUIDE_FILE" "$KIT_DIR/docs/guide-$GUIDE_LANG.md" || :
fi
if [ "$MODE" = solo ] && ! grep -q '^mode: solo' "$ROOT/$CONFIG_FILE"; then
  add_todo "$CONFIG_FILE already existed and was left alone. Add this line to it: mode: solo"
fi

# An existing CODEOWNERS was left alone, so --owner changed nothing in it: print the lines that protect the kit.
CODEOWNERS_LINES=""
if [ "$HOST" = github ] && [ "$HAD_CODEOWNERS" -eq 1 ] && ! grep -q 'tools/req\.py' "$ROOT/.github/CODEOWNERS"; then
  if [ "$REQ_ROOT" = "." ]; then FIRST='*'; else FIRST="/$REQ_ROOT/"; fi
  CODEOWNERS_LINES=$(sed -e '/^# Replace @YOUR_TEAM/d' \
    -e "s|^\* @YOUR_TEAM|$(escape_sed "$FIRST") @YOUR_TEAM|" \
    -e "s|@YOUR_TEAM|$(escape_sed "${OWNER:-@YOUR_TEAM}")|g" "$TEMPLATE/.github/CODEOWNERS")
  add_todo ".github/CODEOWNERS already existed and does not name the kit's files. Add the lines printed below under \"Lines for .github/CODEOWNERS\"."
fi

if [ "$HAD_HOOK" -eq 1 ] && ! grep -q 'tools/req\.sh' "$ROOT/.githooks/pre-commit"; then
  add_todo ".githooks/pre-commit already existed and does not run the requirements check. Add this line to it: sh tools/req.sh check --staged || exit 1"
fi

if [ "$HAD_TOOLS" -eq 1 ]; then
  HAVE_VERSION=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$ROOT/tools/reqlib/__init__.py" 2> /dev/null)
  if [ "$HAVE_VERSION" != "$KIT_VERSION" ]; then
    add_todo "tools/ already existed and is version ${HAVE_VERSION:-2.2.0 or older}; this kit is $KIT_VERSION. Its files were left alone. To update them, run install.sh on this repo with --upgrade (\"Update an installed repo\" in the kit's README)."
  fi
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
  add_todo "core.hooksPath was left unchanged because it is $CURRENT_HOOKS. Add this line to the pre-commit hook in that folder: sh tools/req.sh check --staged || exit 1"
elif (cd "$ROOT" && [ -e "$OLD_HOOK" ]); then
  add_todo "core.hooksPath was not set so the existing $OLD_HOOK hook keeps working. Add this line to that hook: sh tools/req.sh check --staged || exit 1"
else
  git -C "$ROOT" config core.hooksPath .githooks || fail "Could not set core.hooksPath."
fi

# --upgrade leaves these files alone: a team may have changed them. It names the ones that differ from this kit.
DIFFERENT=""
if [ "$UPGRADE" -eq 1 ]; then
  for file in AGENTS.md .githooks/pre-commit .claude/settings.json .github/workflows/requirements.yml \
    templates/requirement.md; do
    dest="$file"
    case "$file" in
      .github/*) [ "$HOST" = github ] || continue ;;
      templates/*) [ "$REQ_ROOT" = "." ] || dest="$REQ_ROOT/$file" ;;
    esac
    [ -e "$ROOT/$dest" ] || continue
    want=$(mktemp) || fail "Could not create a temporary file."
    have=$(mktemp) || fail "Could not create a temporary file."
    if [ "$file" = AGENTS.md ] && [ "$REQ_ROOT" != "." ]; then
      sed 's|^Requirements root: `\.`|Requirements root: `'"$(escape_sed "$REQ_ROOT")"'`|' "$TEMPLATE/$file"
    else
      cat "$TEMPLATE/$file"
    fi | tr -d '\r' > "$want"
    tr -d '\r' < "$ROOT/$dest" > "$have"
    cmp -s "$want" "$have" || DIFFERENT="$DIFFERENT  - $dest  (kit: $TEMPLATE/$file)$NL"
    rm -f "$want" "$have"
  done
fi

# req.py finds its files from its own location, but git commands need the repo as the working folder.
CHECK_OUTPUT=$(cd "$ROOT" && sh "$ROOT/tools/req.sh" check 2>&1)
CHECK_CODE=$?

if [ "$UPGRADE" -eq 1 ]; then
  if [ "${OLD_VERSION:-2.2.0 or older}" != "$KIT_VERSION" ]; then
    add_todo "The tools went from ${OLD_VERSION:-2.2.0 or older} to $KIT_VERSION. Read the entries between the two versions in $KIT_DIR/CHANGELOG.md: each says what an installed repo changes by hand."
  fi
  if [ -n "$DIFFERENT" ]; then
    add_todo "The files under \"Differ from this kit\" were left alone. Compare each with the kit's copy and take the kit's lines, unless the difference is yours."
  fi
  add_todo "Review the changes (git diff) and commit them on a branch of their own: the pull-request check refuses a branch that changes the kit's files together with requirement data."
  add_todo "Update the requirements-flow plugin to $KIT_VERSION on every machine, so that the skills and the tools match."
else
  TEAM_FILE=team.md
  [ "$REQ_ROOT" = "." ] || TEAM_FILE="$REQ_ROOT/team.md"
  if [ "$MODE" = solo ]; then
    add_todo "Add yourself to $TEAM_FILE: one row with your handle, your name and the e-mail your Git commits carry (git config user.email)."
  else
    add_todo "Add the team members to $TEAM_FILE"
  fi
  add_todo "Review the files, commit and push."
  if [ "$HOST" = github ] && [ "$MODE" = solo ]; then
    add_todo "Turn on branch protection on GitHub: require the Requirements check. Mode solo needs no approval by another person; req-decide records your own."
  elif [ "$HOST" = github ]; then
    add_todo "Turn on branch protection on GitHub: require the Requirements check and one approval, and turn on \"Require review from Code Owners\". Without it a change of the kit's files needs no review by the owners in .github/CODEOWNERS."
  else
    add_todo "Make your Git host's pipeline run this on every pull request, with full history fetched: sh tools/req.sh check --base origin/<target branch>"
    if [ "$MODE" = solo ]; then
      add_todo "On the Git host, block the merge while that check fails. Mode solo needs no approval by another person. See \"Other Git hosts\" in the kit's README."
    else
      add_todo "On the Git host, block the merge while that check fails and require one approval; if the host has code owners, require their review for the kit's files. See \"Other Git hosts\" in the kit's README."
    fi
  fi
  if [ "$MODE" = solo ]; then
    add_todo "In every other copy of this repo, run once: git config core.hooksPath .githooks"
  else
    add_todo "Each team member runs this once in their copy: git config core.hooksPath .githooks"
  fi
  add_todo "Each machine needs Python 3.8 or newer."
fi

echo "Repo: $ROOT"
if [ "$UPGRADE" -eq 1 ]; then
  echo "Upgrade: tools ${OLD_VERSION:-2.2.0 or older} -> $KIT_VERSION"
fi
[ -n "$ADDED" ] && printf '\nAdded:\n%s' "$ADDED"
[ -n "$UPDATED" ] && printf '\nUpdated:\n%s' "$UPDATED"
[ -n "$KEPT" ] && printf '\nLeft alone because they already exist:\n%s' "$KEPT"
[ -n "$DIFFERENT" ] && printf '\nDiffer from this kit (left alone):\n%s' "$DIFFERENT"
printf '\nCheck:\n%s\n' "$CHECK_OUTPUT"
printf '\nRemaining steps:\n%s' "$TODO"
[ -n "$CODEOWNERS_LINES" ] && printf '\nLines for .github/CODEOWNERS:\n%s\n' "$CODEOWNERS_LINES"

if [ "$CHECK_CODE" -ne 0 ]; then
  echo
  echo "The flow is installed, but the requirements check failed. Review the result above."
  exit "$CHECK_CODE"
fi
exit 0
