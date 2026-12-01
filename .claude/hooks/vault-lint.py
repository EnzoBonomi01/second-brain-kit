#!/usr/bin/env python3
"""Vault linter: turns vault conventions into checks an agent can't skip.

Usage:
  vault-lint.py FILE...      lint specific files
  vault-lint.py --changed    lint files changed since last commit (+ untracked),
                             plus Recall coverage for changed/deleted Notes/Study notes
  vault-lint.py --all        lint every file (audit; legacy violations included)
  vault-lint.py --inbox      verify Inbox/ is empty (captures and leftover attachments)
  vault-lint.py --recall     full Recall/ audit (coverage, orphans, hashes, note_key) + summary
  vault-lint.py --selftest   run the linter's own tests in a temp dir

Exit 0 = clean, 1 = violations (each line says what to do instead).
Every error message names the fix, so the agent fixes the root cause.

Per-vault settings live in vault.config.json at the vault root (see docs/configuration.md).
Stdlib only: it runs with `python3 -I`.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EM_DASH = "—"
ROOT_FILES = {"CLAUDE.md", "TASKS.md", "README.md", "README.pt-BR.md", "LICENSE", ".gitignore",
              "vault.config.json"}
TOP_DIRS = {"Inbox", "Processed", "Projects", "Notes", "memory", "Study", "Decisions",
            "Recall", "Private", "docs", "studybuddy", ".claude", ".github"}
TASK_RE = re.compile(r"^- \[[ x]\] \*\*[^*]+\*\*( - \S.*)?$")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}")
SKIP_PREFIXES = ("Processed/", ".claude/", ".github/", "Private/", "Study/", "docs/", "studybuddy/")

# ---- Recall (StudyBuddy contract, see docs/recall-spec.md) ----
RECALL_KEYS = ["schema", "note_key", "source", "title", "date", "source_sha256", "updated",
               "status", "skip_reason", "lang", "domain", "cards"]
CARD_KEYS = ["id", "context", "fact", "highlight", "unverified"]
SKIP_REASONS = {"reference", "confidential", "personal", "too-thin", "duplicate", "paused"}
REQUIRED_SRC = ("Notes/", "Study/")          # every .md here needs a recall file
ELIGIBLE_SRC = ("Notes/", "Study/", "Projects/")  # Projects/ is opt-in
NOTE_KEY_RE = re.compile(r"^[0-9a-f]{8}$")
CARD_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
LANG_RE = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")
DOMAIN_WORD_RE = re.compile(r"^([A-Z0-9][A-Za-z0-9&/+.-]*|and|of|&)$")
META_RE = re.compile(r"(?i)\b(your note|this note|the note|in the note|sua nota|nesta nota|na nota|essa nota|"
                     r"captured|capturad[oa]s?|this capture|the course|o curso|neste curso)\b")
TICKET_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,9}-\d+\b")
URL_RE = re.compile(r"https?://|www\.", re.I)
UNVERIFIED_RE = re.compile(r"(?i)\bstatus:\s*unverified\b")


# ---------------------------------------------------------------- config

_CONFIG = None


def config():
    """vault.config.json, with defaults for anything missing."""
    global _CONFIG
    if _CONFIG is None:
        cfg = {}
        try:
            with open(os.path.join(ROOT, "vault.config.json"), encoding="utf-8") as f:
                cfg = json.load(f)
        except (OSError, ValueError):
            pass
        rules = cfg.get("rules") if isinstance(cfg.get("rules"), dict) else {}
        _CONFIG = {
            "sanitize_terms": [t for t in cfg.get("sanitize_terms", []) if isinstance(t, str) and t.strip()],
            "no_em_dash": rules.get("no_em_dash") is True,
            # Review cards in Recall/: required for every Notes/Study note unless /setup turned them off.
            "recall_cards": cfg.get("recall_cards", True) is not False,
            # Work-privacy checks, off unless /setup turned them on ("Will you capture work notes?").
            "block_ticket_ids": rules.get("block_ticket_ids") is True,
            "block_urls": rules.get("block_urls") is True,
        }
    return _CONFIG


def git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "-C", ROOT, *args], capture_output=True, text=True)
    return r.stdout.splitlines() if r.returncode == 0 else []


def claude_md_section(title):
    try:
        text = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    except OSError:
        return ""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)  # template hints are not content
    m = re.search(rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def projects_in_claude_md():
    return set(re.findall(r"`([A-Za-z0-9._-]+)`", claude_md_section("Projects")))


def rel(path):
    p = os.path.relpath(os.path.abspath(path), ROOT)
    return p.replace(os.sep, "/")


# ---------------------------------------------------------------- per-file rules

def check_location(p, errors):
    parts = p.split("/")
    if len(parts) == 1:
        if p not in ROOT_FILES:
            errors.append(f"{p}: loose file at the vault root. Move it to Notes/ or Projects/<name>/.")
        return
    top = parts[0]
    if top not in TOP_DIRS:
        errors.append(f"{p}: folder '{top}/' is not part of the vault structure (see CLAUDE.md > Structure). "
                      "Use an existing folder.")
    elif top == "Projects" and len(parts) > 2 and parts[1] not in projects_in_claude_md():
        errors.append(f"{p}: project '{parts[1]}' is not listed in CLAUDE.md > Projects. "
                      "Add it there as `" + parts[1] + "` or use an existing project.")


def check_em_dash(p, text, errors):
    if not config()["no_em_dash"]:
        return
    for i, line in enumerate(text.splitlines(), 1):
        if EM_DASH in line:
            errors.append(f"{p}:{i}: em dash is not allowed (rules.no_em_dash). Use a comma, colon, period or parentheses.")


def check_note_header(p, text, errors):
    lines = [l for l in text.splitlines() if l.strip()][:6]
    if not lines:
        errors.append(f"{p}: empty note.")
        return
    if lines[0].strip() == "---":
        if not any(DATE_RE.search(l) for l in lines):
            errors.append(f"{p}: frontmatter without a date. Add 'date: YYYY-MM-DD'.")
        return
    if not lines[0].startswith("# "):
        errors.append(f"{p}: a note must start with a '# Title' (or frontmatter with date:).")
    if not any(DATE_RE.search(l) for l in lines):
        errors.append(f"{p}: no date in the first lines. Add 'Captured YYYY-MM-DD' below the title.")


def check_tasks(p, text, errors):
    for section in ("## Active", "## Waiting On", "## Someday", "## Done"):
        if section not in text:
            errors.append(f"{p}: section '{section}' is missing. TASKS.md needs Active / Waiting On / Someday / Done.")
    for i, line in enumerate(text.splitlines(), 1):
        if re.match(r"^\s*[-*] \[", line) and not TASK_RE.match(line):
            errors.append(f"{p}:{i}: task out of format. Use '- [ ] **Task** - context, for whom, due date'.")


def check_processed_immutable(errors):
    """Archived captures are the raw record: additions OK, edits/deletes not."""
    for line in git("diff", "--name-status", "HEAD", "--", "Processed/"):
        status, *names = line.split("\t")
        if status[0] in "MD" or (status[0] == "R" and names[0].startswith("Processed/")):
            what = "edited" if status[0] == "M" else "removed/moved"
            errors.append(f"{names[0]}: a file in Processed/ was {what}. Processed/ is immutable: "
                          f"run 'git checkout HEAD -- \"{names[0]}\"' to restore it.")


# ---------------------------------------------------------------- Recall

def recall_path_for(src):
    """Notes/x.md -> Recall/Notes/x.json"""
    return "Recall/" + src[:-3] + ".json"


def source_for_recall(p):
    """Recall/Notes/x.json -> Notes/x.md"""
    return p[len("Recall/"):-len(".json")] + ".md"


def needs_recall(p):
    return p.startswith(REQUIRED_SRC) and p.endswith(".md")


def sha256_of(p):
    with open(os.path.join(ROOT, p), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sanitize_names():
    """People names that must never appear in a card: **bold** names under CLAUDE.md > People,
    Projects/*/*people*.md, and file names in memory/people/."""
    names = set()
    texts = [claude_md_section("People")]
    proj = os.path.join(ROOT, "Projects")
    if os.path.isdir(proj):
        for d in os.listdir(proj):
            dp = os.path.join(proj, d)
            if os.path.isdir(dp):
                for f in os.listdir(dp):
                    if "people" in f and f.endswith(".md"):
                        try:
                            texts.append(open(os.path.join(dp, f), encoding="utf-8").read())
                        except (OSError, UnicodeDecodeError):
                            pass
    for text in texts:
        for b in re.findall(r"\*\*([^*]+)\*\*", text):
            words = b.replace('"', "").split()
            if 1 <= len(words) <= 4 and all(re.fullmatch(r"[A-Z][a-z]+", w) for w in words):
                names.update(w for w in words if len(w) >= 3)
    pdir = os.path.join(ROOT, "memory", "people")
    if os.path.isdir(pdir):
        for f in os.listdir(pdir):
            if f.endswith(".md"):
                names.update(w.capitalize() for w in f[:-3].split("-") if len(w) >= 3)
    return names


_NAMES = None


def banned_names():
    global _NAMES
    if _NAMES is None:
        _NAMES = sanitize_names()
    return _NAMES


def valid_iso(s):
    if not isinstance(s, str) or not ISO_RE.match(s):
        return False
    try:
        datetime.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def sentence_count(s):
    return max(1, len(re.findall(r"[.!?](?:\s|$)", s.strip())))


def check_card_text(where, field, s, errors):
    m = META_RE.search(s)
    if m:
        errors.append(f"{where}: '{field}' talks about the note/capture/course ('{m.group(0)}'). "
                      "Explain the domain instead; the footer already says where it came from.")
    for t in config()["sanitize_terms"]:
        if t.lower() in s.lower():
            errors.append(f"{where}: '{field}' contains a sanitized term ('{t}', vault.config.json > sanitize_terms). "
                          "Teach the general concept without it.")
    m = TICKET_RE.search(s) if config()["block_ticket_ids"] else None
    if m:
        errors.append(f"{where}: '{field}' contains what looks like a ticket/epic ID ('{m.group(0)}', "
                      "rules.block_ticket_ids). Remove it. If it is a standard name like UTF-8 or ISO-27001, "
                      "turn the rule off in vault.config.json.")
    if config()["block_urls"] and URL_RE.search(s):
        errors.append(f"{where}: '{field}' contains a URL (rules.block_urls). Remove it.")
    for n in banned_names():
        if re.search(rf"\b{re.escape(n)}\b", s):
            errors.append(f"{where}: '{field}' names a person ('{n}'). Sanitize: remove the name.")


def check_recall_file(p, errors):
    """Per-file check for Recall/**/*.json. Coverage of notes is NOT checked here (see --changed/--recall)."""
    full = os.path.join(ROOT, p)
    if not os.path.isfile(full):
        return None
    try:
        raw = open(full, encoding="utf-8").read()
    except UnicodeDecodeError:
        errors.append(f"{p}: not UTF-8. Rewrite the file as UTF-8.")
        return None
    if config()["no_em_dash"] and EM_DASH in raw:
        errors.append(f"{p}: em dash is not allowed in any recall string. Use a comma, colon or period.")

    dupes = []

    def pairs(kv):
        seen = set()
        for k, _ in kv:
            if k in seen:
                dupes.append(k)
            seen.add(k)
        return dict(kv)

    try:
        obj = json.loads(raw, object_pairs_hook=pairs)
    except ValueError as e:
        errors.append(f"{p}: invalid JSON ({e}). Fix the syntax.")
        return None
    if dupes:
        errors.append(f"{p}: duplicate key {sorted(set(dupes))}. Keep only one.")
    if not isinstance(obj, dict):
        errors.append(f"{p}: the recall file must be a JSON object at the top level.")
        return None
    if list(obj.keys()) != RECALL_KEYS:
        missing = [k for k in RECALL_KEYS if k not in obj]
        extra = [k for k in obj if k not in RECALL_KEYS]
        errors.append(f"{p}: wrong keys (missing {missing}, extra {extra}) or out of order. "
                      f"Use exactly: {', '.join(RECALL_KEYS)}.")
        if missing:
            return obj
    if raw != json.dumps(obj, indent=2, ensure_ascii=False) + "\n":
        errors.append(f"{p}: non-standard formatting. Rewrite with json.dumps(obj, indent=2, ensure_ascii=False) "
                      "plus a final newline.")

    if obj["schema"] != 1 or isinstance(obj["schema"], bool):
        errors.append(f"{p}: 'schema' must be 1.")
    if not isinstance(obj["note_key"], str) or not NOTE_KEY_RE.match(obj["note_key"]):
        errors.append(f"{p}: 'note_key' must be 8 lowercase hex chars (e.g. secrets.token_hex(4)). "
                      "Generate it once and never change it.")

    src = obj["source"]
    src_ok = False
    if not isinstance(src, str) or not src.endswith(".md") or not src.startswith(ELIGIBLE_SRC):
        errors.append(f"{p}: 'source' must be a .md in Notes/, Study/ or Projects/.")
    elif not os.path.isfile(os.path.join(ROOT, src)):
        errors.append(f"{p}: source note '{src}' does not exist. If the note moved, 'git mv' this file to the "
                      "mirrored path and update 'source' (keep note_key); if it was deleted, delete this file.")
    elif recall_path_for(src) != p:
        errors.append(f"{p}: not at the mirrored path of '{src}'. Move it with 'git mv' to '{recall_path_for(src)}'.")
    else:
        src_ok = True

    src_text = ""
    if src_ok:
        try:
            src_text = open(os.path.join(ROOT, src), encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            src_text = ""

    title = obj["title"]
    if not isinstance(title, str) or not title.strip():
        errors.append(f"{p}: empty 'title'. Use the note's '# Title'.")
    elif src_text:
        h1 = re.search(r"^# (.+?)\s*$", src_text, re.M)
        if h1 and h1.group(1) != title:
            errors.append(f"{p}: 'title' ('{title}') differs from the note's title ('{h1.group(1)}'). "
                          "Copy the '# Title' without the '# '.")
    if not valid_iso(obj["date"]):
        errors.append(f"{p}: 'date' must be YYYY-MM-DD (when it was learned: frontmatter date: or capture date).")
    if not valid_iso(obj["updated"]):
        errors.append(f"{p}: 'updated' must be YYYY-MM-DD.")
    sha = obj["source_sha256"]
    if not isinstance(sha, str) or not SHA_RE.match(sha):
        errors.append(f"{p}: 'source_sha256' must be the note's sha256 in hex (64 chars).")
    elif src_ok and sha != sha256_of(src):
        errors.append(f"{p}: stale recall: revalidate the cards against the note and update source_sha256.")
    if not isinstance(obj["lang"], str) or not LANG_RE.match(obj["lang"]):
        errors.append(f"{p}: 'lang' must be the note's language code, like \"en\", \"pt\" or \"es\".")
    dom = obj["domain"]
    if not isinstance(dom, str) or not (1 <= len(dom.split()) <= 3) \
            or not all(DOMAIN_WORD_RE.match(w) for w in dom.split()) \
            or not (dom[:1].isupper() or dom[:1].isdigit()):
        errors.append(f"{p}: 'domain' must be 1 to 3 words in Title Case (e.g. \"Databases\", \"Data Privacy\"). "
                      "Reuse an existing domain before creating a new one.")

    status, reason, cards = obj["status"], obj["skip_reason"], obj["cards"]
    if not isinstance(cards, list):
        errors.append(f"{p}: 'cards' must be a list.")
        return obj
    if status == "active":
        if reason is not None:
            errors.append(f"{p}: 'skip_reason' must be null when status is \"active\".")
        if not 1 <= len(cards) <= 6:
            errors.append(f"{p}: an active note needs 1 to 6 cards (has {len(cards)}). "
                          "Cut the weakest ones or mark the note as skip.")
    elif status == "skip":
        if reason not in SKIP_REASONS:
            errors.append(f"{p}: 'skip_reason' must be one of {sorted(SKIP_REASONS)}.")
        if cards:
            errors.append(f"{p}: a skipped note needs 'cards': []. Remove the cards or set status to \"active\".")
    else:
        errors.append(f"{p}: 'status' must be \"active\" or \"skip\".")

    unverified_note = bool(src_text) and bool(UNVERIFIED_RE.search("\n".join(src_text.splitlines()[:15])))
    ids = set()
    for i, c in enumerate(cards):
        where = f"{p}: card {i + 1}"
        if not isinstance(c, dict) or list(c.keys()) != CARD_KEYS:
            errors.append(f"{where}: wrong keys or out of order. Use exactly: {', '.join(CARD_KEYS)}.")
            if not isinstance(c, dict) or any(k not in c for k in CARD_KEYS):
                continue
        cid = c["id"]
        if not isinstance(cid, str) or not CARD_ID_RE.match(cid) or len(cid) > 48:
            errors.append(f"{where}: 'id' must be kebab-case (a-z, 0-9, hyphen), at most 48 chars.")
        elif cid in ids:
            errors.append(f"{where}: 'id' '{cid}' is repeated in this file. Each card needs a unique id.")
        ids.add(cid)
        where = f"{p}: card '{cid}'"
        ctx, fact = c["context"], c["fact"]
        if not isinstance(fact, str) or not 30 <= len(fact) <= 240:
            n = len(fact) if isinstance(fact, str) else "?"
            errors.append(f"{where}: 'fact' must be 30 to 240 chars (has {n}).")
        else:
            check_card_text(where, "fact", fact, errors)
        if not isinstance(ctx, str) or not 80 <= len(ctx) <= 400:
            n = len(ctx) if isinstance(ctx, str) else "?"
            errors.append(f"{where}: 'context' must be 80 to 400 chars (has {n}).")
        else:
            if sentence_count(ctx) > 3:
                errors.append(f"{where}: 'context' must be 1 to 3 sentences. Trim it.")
            check_card_text(where, "context", ctx, errors)
        if not isinstance(c["highlight"], bool):
            errors.append(f"{where}: 'highlight' must be true/false.")
        if not isinstance(c["unverified"], bool):
            errors.append(f"{where}: 'unverified' must be true/false.")
        elif src_text and c["unverified"] != unverified_note:
            errors.append(f"{where}: 'unverified' must be {str(unverified_note).lower()} "
                          "(it mirrors the note's 'status: unverified').")
    return obj


def check_recall_coverage(src, errors):
    """A changed/new Notes or Study note needs a mirrored recall file with a matching hash."""
    rp = recall_path_for(src)
    full = os.path.join(ROOT, rp)
    if not os.path.isfile(full):
        errors.append(f"{src}: note without recall. Create '{rp}' (cards, or skip with a reason), "
                      "following the Recall step of /process-inbox.")
        return
    try:
        obj = json.load(open(full, encoding="utf-8"))
        sha = obj.get("source_sha256")
    except (ValueError, OSError, AttributeError):
        return  # the per-file check reports the broken JSON
    if sha != sha256_of(src):
        errors.append(f"{rp}: stale recall: revalidate the cards against the note and update source_sha256.")


def recall_files_on_disk():
    out = []
    base = os.path.join(ROOT, "Recall")
    for d, _, files in os.walk(base):
        for f in files:
            if f != ".gitkeep" and not f.startswith("."):
                out.append(rel(os.path.join(d, f)))
    return sorted(out)


def required_notes_on_disk():
    out = []
    for top in ("Notes", "Study"):
        for d, _, files in os.walk(os.path.join(ROOT, top)):
            out += [rel(os.path.join(d, f)) for f in files if f.endswith(".md")]
    return sorted(out)


def recall_audit(errors):
    """--recall: every required note covered, no orphans, no stale hashes, note_key unique."""
    keys = {}
    cards = active = skip = optin = 0
    for p in recall_files_on_disk():
        if not p.endswith(".json"):
            errors.append(f"{p}: Recall/ only accepts .json files. Remove or rename it.")
            continue
        obj = check_recall_file(p, errors)
        if not isinstance(obj, dict):
            continue
        k = obj.get("note_key")
        if isinstance(k, str):
            if k in keys:
                errors.append(f"{p}: note_key '{k}' is repeated (also in {keys[k]}). Generate a new one for the newer file.")
            keys.setdefault(k, p)
        if str(obj.get("source", "")).startswith("Projects/"):
            optin += 1
        if obj.get("status") == "active":
            active += 1
            cards += len(obj.get("cards") or [])
        elif obj.get("status") == "skip":
            skip += 1
    for src in required_notes_on_disk() if config()["recall_cards"] else []:
        if not os.path.isfile(os.path.join(ROOT, recall_path_for(src))):
            errors.append(f"{src}: note without recall. Create '{recall_path_for(src)}' (cards, or skip with a reason).")
    return f"recall: {cards} cards in {active} active notes, {skip} skipped, {optin} opt-in from Projects"


def changed_recall_coverage(errors):
    """--changed: coverage/staleness for touched notes, and recall removal for deleted notes."""
    lines = git("diff", "--name-status", "--no-renames", "HEAD")
    deleted = {l.split("\t", 1)[1] for l in lines if l.startswith("D\t")}
    touched = {l.split("\t", 1)[1] for l in lines if l[:1] in "AM"}
    touched |= set(git("ls-files", "--others", "--exclude-standard"))
    required = config()["recall_cards"]
    for src in sorted(touched) if required else []:
        if needs_recall(src) and os.path.isfile(os.path.join(ROOT, src)):
            check_recall_coverage(src, errors)
    for src in sorted(deleted):
        if src.startswith(ELIGIBLE_SRC) and src.endswith(".md") and not os.path.exists(os.path.join(ROOT, src)):
            rp = recall_path_for(src)
            if os.path.isfile(os.path.join(ROOT, rp)):
                errors.append(f"{rp}: note '{src}' was deleted or moved. Delete this recall, or 'git mv' it to the "
                              "new path and update 'source' (keep note_key).")
        if required and src.startswith("Recall/") and src.endswith(".json"):
            s = source_for_recall(src)
            if needs_recall(s) and os.path.isfile(os.path.join(ROOT, s)) and not os.path.isfile(os.path.join(ROOT, src)):
                errors.append(f"{src}: recall deleted but note '{s}' still exists. Restore it with "
                              f"'git checkout HEAD -- \"{src}\"' or recreate it (cards or skip).")


# ---------------------------------------------------------------- main

def lint_file(p, errors):
    full = os.path.join(ROOT, p)
    check_location(p, errors)
    if p.startswith("Recall/") and os.path.isfile(full):
        if p.endswith(".json"):
            check_recall_file(p, errors)
        else:
            errors.append(f"{p}: Recall/ only accepts .json files. Remove or rename it.")
        return
    if p.startswith(SKIP_PREFIXES) or not p.endswith(".md") or not os.path.isfile(full):
        return
    try:
        text = open(full, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        return
    check_em_dash(p, text, errors)
    if p.startswith("Notes/"):
        check_note_header(p, text, errors)
    if p == "TASKS.md":
        check_tasks(p, text, errors)


def changed_files():
    files = set(git("diff", "--name-only", "HEAD")) | set(git("ls-files", "--others", "--exclude-standard"))
    return sorted(f for f in files if os.path.exists(os.path.join(ROOT, f)))


def main(argv):
    errors = []
    summary = None
    if argv and argv[0] == "--selftest":
        return selftest()
    if not argv or argv[0] == "--changed":
        files = changed_files()
        check_processed_immutable(errors)
        changed_recall_coverage(errors)
    elif argv[0] == "--all":
        files = git("ls-files")
    elif argv[0] == "--recall":
        summary = recall_audit(errors)
        files = []
    elif argv[0] == "--inbox":
        inbox = os.path.join(ROOT, "Inbox")
        left = [f for f in os.listdir(inbox) if not f.startswith(".")] if os.path.isdir(inbox) else []
        for f in left:
            if f.endswith(".md"):
                errors.append(f"Inbox/{f}: unprocessed capture. Route its content and move it to Processed/.")
            else:
                errors.append(f"Inbox/{f}: attachment left in Inbox. Move it to the topic's folder "
                              "(Projects/ or Study/).")
        files = []
    else:
        files = [rel(a) for a in argv]
    for p in files:
        if p.endswith(".gitkeep"):
            continue
        lint_file(p, errors)
    if errors:
        print("vault-lint: fix these before moving on:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
    if summary:
        print(summary)
    return 1 if errors else 0


# ---------------------------------------------------------------- selftest

def selftest():
    import shutil
    import tempfile

    global ROOT, _NAMES, _CONFIG
    saved = ROOT, _NAMES, _CONFIG
    tmp = tempfile.mkdtemp(prefix="vault-lint-selftest-")
    failures = []

    def w(path, text):
        full = os.path.join(tmp, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def dump(obj):
        return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"

    def expect(label, errs, needle):
        if needle is None:
            if errs:
                failures.append(f"{label}: expected no errors, got {errs}")
        elif not any(needle in e for e in errs):
            failures.append(f"{label}: expected an error containing '{needle}', got {errs}")

    try:
        ROOT = tmp
        _NAMES = _CONFIG = None
        w("vault.config.json", dump({"sanitize_terms": ["Acme Corp"],
                                     "rules": {"no_em_dash": True, "block_ticket_ids": True, "block_urls": True}}))
        w("CLAUDE.md", "# x\n\n## People\n\n<!-- - **Full Name**: role. -->\n- **Jane Doe**: manager.\n\n"
                       "## Projects\n\n<!-- - `folder-name`: what it is. -->\n- `garden`: side project.\n")
        note = "---\ndate: 2026-08-19\nstatus: unverified\n---\n\n# MVCC and concurrency\n\nMVCC keeps row versions.\n"
        w("Notes/mvcc.md", note)
        w("Notes/other.md", "# Other\n\n2026-08-20\n\nShort.\n")
        w("Notes/uncovered.md", "# Uncovered\n\n2026-08-21\n\nNothing yet.\n")
        sha = hashlib.sha256(note.encode()).hexdigest()
        card = {
            "id": "mvcc-keeps-row-versions",
            "context": "Databases run many transactions at once, so the engine needs a way to stop concurrent "
                       "reads and writes from blocking each other.",
            "fact": "MVCC keeps several versions of each row, so readers see a consistent snapshot and never block writers.",
            "highlight": False,
            "unverified": True,
        }
        good = {"schema": 1, "note_key": "7f3a9c1e", "source": "Notes/mvcc.md", "title": "MVCC and concurrency",
                "date": "2026-08-19", "source_sha256": sha, "updated": "2026-11-24", "status": "active",
                "skip_reason": None, "lang": "en", "domain": "Databases", "cards": [card]}

        def run(path, obj=None, raw=None):
            w(path, raw if raw is not None else dump(obj))
            errs = []
            check_recall_file(path, errs)
            return errs

        expect("good", run("Recall/Notes/mvcc.json", good), None)

        def variant(**kw):
            o = json.loads(json.dumps(good))
            o.update(kw)
            return o

        def card_variant(**kw):
            c = dict(card)
            c.update(kw)
            return variant(cards=[c])

        expect("invalid json", run("Recall/Notes/mvcc.json", raw="{nope"), "invalid JSON")
        expect("schema", run("Recall/Notes/mvcc.json", variant(schema=2)), "'schema' must be 1")
        expect("hash", run("Recall/Notes/mvcc.json", variant(source_sha256="0" * 64)), "stale recall")
        expect("note_key", run("Recall/Notes/mvcc.json", variant(note_key="XYZ")), "'note_key'")
        expect("mirror", run("Recall/Notes/wrong-place.json", good), "mirrored path")
        expect("source gone", run("Recall/Notes/gone.json", variant(source="Notes/gone.md")), "does not exist")
        expect("source ineligible", run("Recall/Decisions/x.json", variant(source="Decisions/x.md")), "'source' must")
        expect("skip with cards", run("Recall/Notes/mvcc.json", variant(status="skip", skip_reason="reference")), "cards': []")
        expect("skip without reason", run("Recall/Notes/mvcc.json", variant(status="skip", cards=[])), "'skip_reason' must be one of")
        expect("active without cards", run("Recall/Notes/mvcc.json", variant(cards=[])), "1 to 6 cards")
        expect("7 cards", run("Recall/Notes/mvcc.json", variant(cards=[dict(card, id=f"c{i}") for i in range(7)])), "1 to 6 cards")
        expect("repeated id", run("Recall/Notes/mvcc.json", variant(cards=[card, card])), "repeated")
        expect("id format", run("Recall/Notes/mvcc.json", card_variant(id="Bad_ID")), "kebab-case")
        expect("short fact", run("Recall/Notes/mvcc.json", card_variant(fact="too short")), "30 to 240")
        expect("short context", run("Recall/Notes/mvcc.json", card_variant(context="short")), "80 to 400")
        expect("em dash", run("Recall/Notes/mvcc.json", card_variant(fact=card["fact"] + " " + EM_DASH + " always.")), "em dash")
        expect("meta", run("Recall/Notes/mvcc.json", card_variant(context="In your note " + card["context"])), "talks about the note")
        expect("sanitized term", run("Recall/Notes/mvcc.json", card_variant(fact="At Acme Corp, " + card["fact"])), "sanitized term")
        expect("ticket", run("Recall/Notes/mvcc.json", card_variant(fact=card["fact"] + " See PROJ-123.")), "ticket")
        expect("person", run("Recall/Notes/mvcc.json", card_variant(fact="Jane says " + card["fact"])), "names a person")
        expect("url", run("Recall/Notes/mvcc.json", card_variant(fact=card["fact"] + " https://x.io")), "URL")
        expect("unverified", run("Recall/Notes/mvcc.json", card_variant(unverified=False)), "'unverified' must be true")
        expect("order", run("Recall/Notes/mvcc.json", raw=dump({k: good[k] for k in reversed(RECALL_KEYS)})), "out of order")
        expect("formatting", run("Recall/Notes/mvcc.json", raw=json.dumps(good)), "formatting")
        expect("title", run("Recall/Notes/mvcc.json", variant(title="Wrong")), "'title'")
        expect("domain", run("Recall/Notes/mvcc.json", variant(domain="databases stuff here now")), "'domain'")
        expect("lang", run("Recall/Notes/mvcc.json", variant(lang="english")), "'lang'")
        expect("lang es", run("Recall/Notes/mvcc.json", variant(lang="es")), None)

        # location and per-file rules
        errs = []
        check_location("Content/Blog/post.md", errs)
        expect("unknown folder", errs, "not part of the vault structure")
        errs = []
        check_location("Projects/garden/plan.md", errs)
        expect("listed project", errs, None)
        errs = []
        check_location("Projects/secret/plan.md", errs)
        expect("unlisted project", errs, "not listed")
        errs = []
        check_location("Projects/folder-name/plan.md", errs)
        expect("template hint is not a project", errs, "not listed")
        if banned_names() != {"Jane", "Doe"}:
            failures.append(f"banned names from People: got {sorted(banned_names())}, want Jane, Doe")
        errs = []
        check_location("random.txt", errs)
        expect("loose root file", errs, "loose file")
        errs = []
        check_tasks("TASKS.md", "## Active\n- [ ] do it\n## Waiting On\n## Someday\n## Done\n", errs)
        expect("task format", errs, "out of format")
        errs = []
        check_note_header("Notes/x.md", "# Title only\n\nNo date here.\n", errs)
        expect("note date", errs, "no date")

        # em dash, ticket-ID and URL rules are opt-in: standard names and public links pass by default
        _CONFIG = None
        w("vault.config.json", dump({}))
        expect("em dash off", run("Recall/Notes/mvcc.json", card_variant(fact=card["fact"] + " " + EM_DASH + " ok.")), None)
        expect("ticket rule off", run("Recall/Notes/mvcc.json",
                                      card_variant(fact="Passwords are hashed with SHA-256 and stored as UTF-8 text.")), None)
        expect("url rule off", run("Recall/Notes/mvcc.json",
                                   card_variant(fact=card["fact"] + " Docs: https://www.postgresql.org")), None)
        _CONFIG = None
        w("vault.config.json", dump({"sanitize_terms": ["Acme Corp"],
                                     "rules": {"no_em_dash": True, "block_ticket_ids": True, "block_urls": True}}))

        # full audit: restore good file, clean up strays, add a skip + a duplicate note_key + an orphan
        for stray in ("Recall/Notes/wrong-place.json", "Recall/Notes/gone.json", "Recall/Decisions/x.json"):
            os.remove(os.path.join(tmp, stray))
        w("Recall/Notes/mvcc.json", dump(good))
        other_sha = hashlib.sha256(open(os.path.join(tmp, "Notes/other.md"), "rb").read()).hexdigest()
        skip = variant(note_key="7f3a9c1e", source="Notes/other.md", title="Other", date="2026-08-20",
                       source_sha256=other_sha, status="skip", skip_reason="too-thin", cards=[])
        w("Recall/Notes/other.json", dump(skip))
        errs = []
        summary = recall_audit(errs)
        expect("audit note_key", errs, "note_key '7f3a9c1e' is repeated")
        expect("audit coverage", errs, "Notes/uncovered.md: note without recall")
        if summary != "recall: 1 cards in 1 active notes, 1 skipped, 0 opt-in from Projects":
            failures.append(f"audit summary: got '{summary}'")

        # --changed: a new note without recall is caught; a deleted note with recall left behind is caught
        g = ["git", "-C", tmp, "-c", "user.email=t@t", "-c", "user.name=t"]
        if subprocess.run(g + ["init", "-q"], capture_output=True).returncode == 0:
            w("Recall/Notes/other.json", dump(dict(skip, note_key="0a0a0a0a")))
            subprocess.run(g + ["add", "-A"], capture_output=True)
            subprocess.run(g + ["commit", "-qm", "init"], capture_output=True)
            w("Notes/fresh.md", "# Fresh\n\n2026-11-24\n\nNew.\n")
            os.remove(os.path.join(tmp, "Notes/other.md"))
            errs = []
            changed_recall_coverage(errs)
            expect("changed new note", errs, "Notes/fresh.md: note without recall")
            expect("changed deleted note", errs, "Recall/Notes/other.json: note 'Notes/other.md' was deleted")
            with open(os.path.join(tmp, "Notes/mvcc.md"), "a", encoding="utf-8") as f:
                f.write("\nMore.\n")
            errs = []
            changed_recall_coverage(errs)
            expect("changed edited note", errs, "Recall/Notes/mvcc.json: stale recall")

            # recall_cards off: notes no longer need cards, but leftover recall files still must not dangle
            _CONFIG = None
            w("vault.config.json", dump({"recall_cards": False}))
            errs = []
            changed_recall_coverage(errs)
            if any("note without recall" in e or "stale recall" in e for e in errs):
                failures.append(f"recall_cards off: notes still required cards: {errs}")
            expect("recall off keeps orphan check", errs, "Recall/Notes/other.json: note 'Notes/other.md' was deleted")
            errs = []
            recall_audit(errs)
            if any("note without recall" in e for e in errs):
                failures.append(f"recall_cards off: audit still required coverage: {errs}")
        else:
            failures.append("git init failed in the temp dir; the --changed test did not run")
    finally:
        ROOT, _NAMES, _CONFIG = saved
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        print("vault-lint selftest: FAILED", file=sys.stderr)
        for f in failures:
            print("  - " + f, file=sys.stderr)
        return 1
    print("vault-lint selftest: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
