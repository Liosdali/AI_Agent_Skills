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
expect_grep "a guide for people" GUIDE.md "the guide for people, in English"
expect_has "  - GUIDE.md" "the guide is listed as added"
echo "our own guide" > "$P/GUIDE.md"
install "$P"
expect_grep "our own guide" GUIDE.md "a guide the team changed is left alone"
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
expect_file requirements/GUIDE.md "guide for people under req-root"
if [ -e "$P/GUIDE.md" ]; then bad "no guide at root"; else ok "no guide at root"; fi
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

echo "=== existing hook and CODEOWNERS ==="
new_repo hookowners
mkdir -p "$P/.githooks" "$P/.github"
printf '#!/bin/sh\nexit 0\n' > "$P/.githooks/pre-commit"
printf '* @someone\n' > "$P/.github/CODEOWNERS"
install "$P" --owner org/req
expect_code 0 "install next to an existing hook and CODEOWNERS succeeds"
expect_grep "exit 0" .githooks/pre-commit "existing pre-commit unchanged"
expect_grep "* @someone" .github/CODEOWNERS "existing CODEOWNERS unchanged"
expect_has ".githooks/pre-commit already existed and does not run the requirements check" "todo names the hook"
expect_has "sh tools/req.sh check --staged || exit 1" "todo gives the hook line"
expect_has ".github/CODEOWNERS already existed and does not name the kit's files" "todo names CODEOWNERS"
expect_has "/tools/reqlib/ @org/req" "CODEOWNERS lines printed with the owner"
case "$OUT" in *"tools/ already existed"*) bad "no tools note when tools/ is new" "$OUT" ;; *) ok "no tools note when tools/ is new" ;; esac

echo "=== tools/ of an older kit ==="
new_repo oldkit
mkdir -p "$P/tools/reqlib"
: > "$P/tools/reqlib/__init__.py"   # 2.2.0 had an empty file here; the other files come from this kit
install "$P"
expect_code 3 "a tools/ folder mixed from two versions does not pass as checked"
expect_has "the requirements tools cannot be loaded" "the check says the tools are mixed"
expect_has "tools/ already existed and is version 2.2.0 or older" "todo names the older tools"
expect_has "Update an installed repo" "todo points at the update steps"
expect_has "run install.sh on this repo with --upgrade" "todo names --upgrade"

echo "=== fresh install has no such notes ==="
new_repo freshnote
install "$P"
case "$OUT" in *"already existed and does not"*|*"tools/ already existed"*|*"Lines for .github/CODEOWNERS"*)
  bad "no such notes on a fresh install" "$OUT" ;; *) ok "no such notes on a fresh install" ;; esac
if grep -qF 'check --staged' "$P/.githooks/pre-commit"; then ok "pre-commit checks the index"; else bad "pre-commit checks the index"; fi

echo "=== option values ==="
new_repo badvalue
install "$P" --req-root "my reqs"
expect_code 1 "--req-root with a space rejected"
install "$P" --req-root 'a"b'
expect_code 1 "--req-root with a quote rejected"
if [ -e "$P/tools" ]; then bad "nothing installed after a rejected value"; else ok "nothing installed after a rejected value"; fi
install "$P" --owner "org/req team"
expect_code 1 "--owner with a space rejected"
install "$P" --owner 'a"b'
expect_code 1 "--owner with a quote rejected"

echo "=== options ==="
new_repo tr
install "$P" --lang tr
expect_code 0 "--lang tr succeeds"
expect_grep "lang: tr" req.config "lang: tr written"
expect_grep "insanlar için kılavuz" GUIDE.md "the guide for people, in Turkish"
expect_file smells-tr.txt "the Turkish word list"
rm "$P/GUIDE.md"
install "$P"
expect_grep "insanlar için kılavuz" GUIDE.md "a later run takes the language from req.config, not from --lang"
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

echo "=== mode ==="
new_repo teammode
install "$P"
expect_grep "mode: team" req.config "default mode team"
expect_file risk-topics.txt "risk topics installed"
expect_has "Add the team members to team.md" "team: add the members"
expect_has "require the Requirements check and one approval" "team: one approval"
expect_has "Require review from Code Owners" "team: code owners review"
expect_grep "| handle | name | email | aliases |" team.md "team.md has the aliases column"
expect_grep "# vote_identity: email" req.config "req.config names the vote settings"
new_repo solo
install "$P" --mode solo
expect_code 0 "--mode solo succeeds, check passes"
expect_grep "mode: solo" req.config "mode solo written"
expect_has "Add yourself to team.md" "solo: add yourself"
expect_has "Mode solo needs no approval by another person" "solo: no approval by another person"
case "$OUT" in *"one approval"*|*"Each team member"*) bad "solo: no teammate step" "$OUT" ;; *) ok "solo: no teammate step" ;; esac
install "$P" --mode solo --req-root .
case "$OUT" in *"already existed and was left alone. Add this line"*) bad "solo twice: config already solo" "$OUT" ;; *) ok "solo twice: config already solo" ;; esac
new_repo solonested
install "$P" --mode solo --req-root requirements --host other
expect_grep "mode: solo" requirements/req.config "mode solo written under the req root"
expect_file requirements/risk-topics.txt "risk topics under the req root"
expect_has "block the merge while that check fails. Mode solo" "solo on another host"
new_repo late
install "$P"
install "$P" --mode solo
expect_has "req.config already existed and was left alone. Add this line to it: mode: solo" "existing config: todo names the line"
new_repo badmode
install "$P" --mode duo
expect_code 1 "--mode duo rejected"
new_repo badroot
install "$P" --req-root ../x
expect_code 1 "--req-root ../x rejected"
expect_has "must be relative" "relative error explained"

echo "=== --upgrade ==="
KIT_VERSION=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$TEMPLATE/tools/reqlib/__init__.py")
commit_all() { git -C "$P" add -A > /dev/null 2>&1 && git -C "$P" commit -q -m "$1" > /dev/null 2>&1 || bad "commit: $1"; }
new_repo upgrade
install "$P" --req-root requirements --agents-skills
expect_code 0 "install before the upgrade"
commit_all "the installed kit"
# what an older kit leaves behind: another version, a module this kit dropped, an old skill, a hook of the team
sed -i 's/^__version__ = ".*"$/__version__ = "2.3.0"/' "$P/tools/reqlib/__init__.py"
echo "# dropped" > "$P/tools/reqlib/gone.py"
echo "old skill" > "$P/.agents/skills/req-write/SKILL.md"
echo "# ours" >> "$P/.githooks/pre-commit"
echo "| ayse | Ayse | ayse@x.invalid | |" >> "$P/requirements/team.md"
rm "$P/requirements/GUIDE.md"  # kits before 2.6.0 installed no guide for people
install "$P" --upgrade
expect_code 1 "--upgrade refuses while tools/ has uncommitted changes"
expect_has "tools/ has uncommitted changes" "the refusal says why"
commit_all "an older kit"
install "$P" --upgrade
expect_code 0 "--upgrade succeeds and the check passes"
expect_has "Upgrade: tools 2.3.0 -> $KIT_VERSION" "the two versions are named"
expect_grep "__version__ = \"$KIT_VERSION\"" tools/reqlib/__init__.py "the tools are this kit's"
expect_grep '"REQ_ROOT", "requirements"' tools/req.py "the requirements root is kept"
expect_grep "a guide for people" requirements/GUIDE.md "--upgrade adds the guide to a repo that has none"
expect_has "  - requirements/GUIDE.md" "and names it as added"
if [ -e "$P/tools/reqlib/gone.py" ]; then bad "a module this kit dropped is removed"; else ok "a module this kit dropped is removed"; fi
expect_has "tools/reqlib/gone.py (removed" "and the removal is named"
if cmp -s "$KIT/skills/req-write/SKILL.md" "$P/.agents/skills/req-write/SKILL.md"; then ok "copied skills are refreshed"; else bad "copied skills are refreshed"; fi
expect_grep "# ours" .githooks/pre-commit "a hook the team changed is left alone"
expect_has "  - .githooks/pre-commit  (kit: " "and named as different"
case "$OUT" in *"  - AGENTS.md  (kit: "*|*"  - .claude/settings.json  (kit: "*) bad "unchanged kit files are not named" "$OUT" ;; *) ok "unchanged kit files are not named" ;; esac
expect_grep "ayse@x.invalid" requirements/team.md "team.md is left alone"
case "$OUT" in *"Add the team members"*|*"branch protection"*) bad "no first-install steps" "$OUT" ;; *) ok "no first-install steps" ;; esac
expect_has "commit them on a branch of their own" "the kit change travels alone"
expect_has "CHANGELOG.md" "the changelog is named"
commit_all "the upgraded kit"
install "$P" --upgrade
expect_code 0 "--upgrade twice succeeds"
case "$OUT" in *"Updated:"*|*"The tools went from"*) bad "a second upgrade changes nothing" "$OUT" ;; *) ok "a second upgrade changes nothing" ;; esac
install "$P" --upgrade --req-root other
expect_code 1 "--upgrade with another requirements root rejected"
expect_has "keeps the requirements root of the installed tools (requirements)" "the error names the root"
new_repo upgradeother
install "$P" --host other
commit_all "the kit of another host"
install "$P" --upgrade
expect_code 0 "--upgrade on a repo of another host"
if [ -e "$P/.github" ]; then bad "no .github/ files after the upgrade"; else ok "no .github/ files after the upgrade"; fi
new_repo noupgrade
install "$P" --upgrade
expect_code 1 "--upgrade without an installed kit rejected"
expect_has "Run install.sh without --upgrade" "the error names the way"

mkdir -p "$WORK/not-git"
install "$WORK/not-git"
expect_code 1 "non-git target rejected"

echo
echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
