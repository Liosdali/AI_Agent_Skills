#!/bin/bash
# Tests install.sh in temporary repos. Usage: bash tests/test-install.sh

KIT=$(cd "$(dirname "$0")/.." && pwd) || exit 1
TEMPLATE="$KIT/template"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/req-install-test.XXXXXX") || exit 1
trap 'rm -rf "$WORK"' EXIT

export GIT_CONFIG_GLOBAL="$WORK/gitconfig"
export GIT_CONFIG_NOSYSTEM=1
: > "$GIT_CONFIG_GLOBAL"

PASS=0
FAIL=0
ok()  { PASS=$((PASS + 1)); echo "ok   - $1"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL - $1"; [ -n "${2:-}" ] && printf '%s\n' "$2" | sed 's/^/       /'; }

new_repo() {
  P="$WORK/$1"
  mkdir -p "$P"
  git -C "$P" init -q
  git -C "$P" config user.name test
  git -C "$P" config user.email test@example.invalid
}
install() { OUT=$(sh "$KIT/install.sh" "$@" 2>&1); CODE=$?; }
expect_code() { if [ "$CODE" = "$1" ]; then ok "$2"; else bad "$2 (exit $CODE, expected $1)" "$OUT"; fi; }
expect_has()  { case "$OUT" in *"$1"*) ok "$2" ;; *) bad "$2" "$OUT" ;; esac; }
expect_file() { if [ -e "$P/$1" ]; then ok "$2"; else bad "$2 ($1 missing)"; fi; }
expect_grep() { if grep -qF -- "$1" "$P/$2"; then ok "$3"; else bad "$3" "$(cat "$P/$2")"; fi; }
expect_nogrep() { if grep -qF -- "$1" "$P/$2"; then bad "$3" "$(cat "$P/$2")"; else ok "$3"; fi; }

echo "=== dedicated repo, defaults ==="
new_repo dedicated
install "$P"
expect_code 0 "install succeeds, check passes"
expect_file tools/req.py "tools/req.py at root"
expect_file team.md "team.md at root"
expect_grep '"REQ_ROOT", "."' tools/req.py "REQ_ROOT left as ."
expect_grep "lang: en" req.config "default language en"
expect_grep 'Requirements root: `.`' AGENTS.md "AGENTS.md names root ."
expect_grep '* @YOUR_TEAM' .github/CODEOWNERS "CODEOWNERS owns everything when root is ."
expect_grep '/tools/reqlib/ @YOUR_TEAM' .github/CODEOWNERS "CODEOWNERS owns reqlib"
expect_grep '*.md text eol=lf' .gitattributes "md LF rule for root ."
expect_nogrep '* text=auto' .gitattributes "no repo-wide text rule"
expect_has "Remaining steps:" "remaining steps printed"
expect_has "@YOUR_TEAM" "owner reminder when none given"
if [ "$(git -C "$P" config core.hooksPath)" = ".githooks" ]; then ok "core.hooksPath set"; else bad "core.hooksPath set"; fi
if git -C "$P" ls-files -s .githooks/pre-commit | grep -q '^100755'; then ok "pre-commit staged executable"; else bad "pre-commit staged executable"; fi
[ -x "$P/tools/req.sh" ] && ok "req.sh executable" || bad "req.sh executable"
MISSING=""
while IFS= read -r f; do
  [ -e "$P/$f" ] || MISSING="$MISSING $f"
done < <(cd "$TEMPLATE" && find . -type f -not -path '*/__pycache__/*' | sed 's|^\./||')
if [ -z "$MISSING" ]; then ok "every template file installed"; else bad "every template file installed" "$MISSING"; fi

echo "=== --req-root requirements ==="
new_repo sub
install "$P" --req-root requirements
expect_code 0 "install with req-root succeeds"
expect_file requirements/team.md "team.md under req-root"
expect_file requirements/reqs/.gitkeep "reqs under req-root"
expect_file requirements/refine/.gitkeep "refine under req-root"
expect_file requirements/absolutes-en.txt "absolute-term list under req-root"
expect_file requirements/glossary.md "glossary under req-root"
if [ -e "$P/absolutes-en.txt" ]; then bad "no word list at root"; else ok "no word list at root"; fi
expect_file tools/req.py "tools stay at root"
expect_file AGENTS.md "AGENTS.md stays at root"
expect_grep '"REQ_ROOT", "requirements"' tools/req.py "REQ_ROOT rewritten"
expect_grep 'Requirements root: `requirements`' AGENTS.md "AGENTS.md names the root"
expect_nogrep 'Requirements root: `.`' AGENTS.md "AGENTS.md root placeholder replaced"
expect_grep '/requirements/ @YOUR_TEAM' .github/CODEOWNERS "CODEOWNERS owns the req-root"
expect_nogrep '* @YOUR_TEAM' .github/CODEOWNERS "CODEOWNERS does not own the whole code repo"
expect_grep '/tools/req.py @YOUR_TEAM' .github/CODEOWNERS "CODEOWNERS owns req.py"
expect_grep 'requirements/**/*.md text eol=lf' .gitattributes "md LF rule limited to req-root"
if grep -qxF '*.md text eol=lf' "$P/.gitattributes"; then bad "no repo-wide md rule" "$(cat "$P/.gitattributes")"; else ok "no repo-wide md rule"; fi
printf '# keep\n' > "$P/keep.txt"
if git -C "$P" check-attr eol -- keep.txt src/app.md | grep -q 'eol: lf'; then
  bad "code files keep their line endings" "$(git -C "$P" check-attr eol -- keep.txt src/app.md)"
else ok "code files keep their line endings"; fi
if git -C "$P" check-attr eol -- requirements/reqs/pay/x.md tools/reqlib/model.py | grep -c 'eol: lf' | grep -q 2; then
  ok "kit and requirement files are LF"; else bad "kit and requirement files are LF"; fi
if [ -e "$P/team.md" ]; then bad "no team.md at root"; else ok "no team.md at root"; fi

echo "=== existing files ==="
new_repo existing
printf '# mine\n' > "$P/AGENTS.md"
printf '# my team\n' > "$P/team.md"
install "$P"
expect_code 0 "install with existing files succeeds"
expect_grep "# mine" AGENTS.md "AGENTS.md unchanged"
expect_grep "# my team" team.md "team.md unchanged"
LEFT=${OUT#*Left alone}
case "$LEFT" in *"  - AGENTS.md"*"  - team.md"*) ok "both listed under Left alone" ;; *) bad "both listed under Left alone" "$OUT" ;; esac

echo "=== existing tools/req.py with another root ==="
new_repo oldtools
mkdir -p "$P/tools"
cp "$TEMPLATE/tools/req.py" "$P/tools/req.py"
install "$P" --req-root requirements
expect_grep '"REQ_ROOT", "."' tools/req.py "existing req.py left alone"
expect_has 'tools/req.py already existed and its REQ_ROOT is not "requirements"' "REQ_ROOT mismatch todo"
new_repo sametools
mkdir -p "$P/tools"
cp "$TEMPLATE/tools/req.py" "$P/tools/req.py"
install "$P"
case "$OUT" in *"its REQ_ROOT is not"*) bad "no todo when REQ_ROOT matches" "$OUT" ;; *) ok "no todo when REQ_ROOT matches" ;; esac

echo "=== --agents-skills ==="
new_repo noskills
install "$P"
if [ -e "$P/.agents" ]; then bad "no .agents without the flag"; else ok "no .agents without the flag"; fi
new_repo skills
install "$P" --agents-skills
expect_code 0 "--agents-skills succeeds"
expect_file .agents/skills/req-write/SKILL.md "req-write skill copied"
expect_file .agents/skills/req-write/refine-format.md "req-write support file copied"
expect_file .agents/skills/req-write/questions/product.md "req-write question banks copied"
expect_file .agents/skills/req-write/questions/examples.md "example question bank copied"
expect_file .agents/skills/req-write/writing-tr.md "Turkish writing guide copied"
expect_file .agents/skills/req-compare/req-reviewer.md "reviewer copied next to req-compare"
expect_file .agents/skills/req-check/req-quality-reviewer.md "quality reviewer copied next to req-check"
expect_file .agents/skills/req-gaps/SKILL.md "req-gaps skill copied"
expect_file .agents/skills/req-flow/SKILL.md "req-flow skill copied next to the stage skills it runs"
expect_file .agents/skills/req-decide/SKILL.md "req-decide skill copied"
expect_file .agents/skills/req-implement/SKILL.md "req-implement skill copied"
expect_file .agents/skills/req-verify/SKILL.md "req-verify skill copied"
if [ -e "$P/.agents/skills/install" ]; then bad "install skill is not copied"; else ok "install skill is not copied"; fi
new_repo keepskill
mkdir -p "$P/.agents/skills/req-write"
printf '# mine
' > "$P/.agents/skills/req-write/SKILL.md"
install "$P" --agents-skills
expect_code 0 "--agents-skills with an existing skill succeeds"
expect_grep "# mine" .agents/skills/req-write/SKILL.md "existing skill unchanged"
LEFT=${OUT#*Left alone}
case "$LEFT" in *"  - .agents/skills/req-write/SKILL.md"*) ok "existing skill listed under Left alone" ;; *) bad "existing skill listed under Left alone" "$OUT" ;; esac
expect_file .agents/skills/req-write/refine-format.md "other files of that skill still copied"

echo "=== options ==="
new_repo tr
install "$P" --lang tr
expect_code 0 "--lang tr succeeds"
expect_grep "lang: tr" req.config "lang: tr written"
new_repo de
install "$P" --lang de
expect_code 1 "--lang de rejected"
new_repo owner
install "$P" --owner org/req
expect_code 0 "--owner succeeds"
expect_grep "@org/req" .github/CODEOWNERS "owner set"
expect_nogrep "@YOUR_TEAM" .github/CODEOWNERS "placeholder gone"
new_repo otherhost
install "$P" --host other
expect_code 0 "--host other succeeds, check passes"
if [ -e "$P/.github" ]; then bad "no .github folder on another host"; else ok "no .github folder on another host"; fi
expect_file tools/req.py "tools installed on another host"
expect_file .githooks/pre-commit "commit hook installed on another host"
expect_has "sh tools/req.sh check --base origin/<target branch>" "pipeline command named"
case "$OUT" in *"GitHub"*|*"@YOUR_TEAM"*) bad "no GitHub step on another host" "$OUT" ;; *) ok "no GitHub step on another host" ;; esac
new_repo badhost
install "$P" --host svn
expect_code 1 "--host svn rejected"
new_repo badroot
install "$P" --req-root ../x
expect_code 1 "--req-root ../x rejected"
expect_has "must be relative" "relative error explained"
mkdir -p "$WORK/not-git"
install "$WORK/not-git"
expect_code 1 "non-git target rejected"

echo
echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
