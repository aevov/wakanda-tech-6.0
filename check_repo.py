#!/usr/bin/env python3
"""Grade the wakanda-tech-6.0 record: every figure recomputed, every citation resolved by line, every claim bounded.

usage: python3 check_repo.py             # the offline cells over the committed tree
       python3 check_repo.py --selftest  # break each input a cell grades and require that cell to name it
       python3 check_repo.py --net       # plus the GitHub listing the series-end count reads and the root
                                         # document the section at the end of the Ifá section names
       python3 check_repo.py --print     # reprint the derived reads and exit 0

The record's claim is that nothing in it is typed in. This file repeats each derivation with its own reads —
git objects at the commits the record names, the estate's wave-ladder instrument, the live tips of the three
archive generations — and compares the result with the bytes the record prints, so a figure that stopped
following its source is a finding rather than a smaller publish.

Two things this file does not do. It does not write to a sibling clone: a mutant edits an in-memory copy of the
record or of a derived read, because a gate that mutates another lane's tree invalidates a run in flight and
leaves every digest matching. It does not grade licence compatibility: it reads both LICENSE headers and prints
each term, because compatibility is a legal question and not a repository read.

A cell is graded by at least one named mutant in --selftest, and the run fails if any cell has none: a check no
edit can break grades nothing.

The clone layout is this workspace's. W6_SCRATCH points at the directory whose children CLONES names, and the
two nested paths (aevcoin-repo/repo, philosophy-of-intelligence/repo) are that layout's own. A clone that is
absent makes its cells fail with the path named, which is a refusal and not a pass.
"""
import csv
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
README_PATH = os.path.join(HERE, "README.md")
SCRATCH = os.environ.get("W6_SCRATCH") or os.path.dirname(HERE)
REPO = "aevov/wakanda-tech-6.0"
BRANCH = "main"

# The two paths this repository tracks. 5.0 tracks one, and the estate's two most recent designated records
# carry a checker beside the record, so this one carries two.
MANIFEST = ["README.md", "check_repo.py"]

CLONES = {
    "3.0": "wakanda-tech-3.0",
    "4.0": "wakanda-tech-4.0",
    "5.0": "wakanda-tech-5.0",
    "aevcoin": "aevcoin-repo/repo",
    "openmeshwork": "openmeshwork-repo",
    "opensi": "opensi-repo",
    "thermics": "thermics-repo",
    "qws": "quantum-web-standards",
    "philosophy": "philosophy-of-intelligence/repo",
    "auf": "auf-repo",
    "auf-papers": "auf-papers",
}

# The commits the record names. A citation whose commit is None resolves at the live tip the LINEAGE cell reads,
# so a sibling that gains a commit re-grades the lines the record cites there.
PINS = {
    "openmeshwork": "8c8374a0f6d7bc815e1113ccb6c6fe22385a116c",
    "aevcoin": "ae5d07074b9ccfdf6401507ab2ae3732481c5593",
    "opensi": "aa7a1563f2d8d1ef77b25a49697bbaef4a5813d5",
    "thermics": "4b1de42b0f25e265120229e603f317a8c26749d5",
    "qws": "3eb0c5f795d470b64f132045f3a2905bc7e4abd7",
    "philosophy": "89cbe4a48917c5e680351c97282b01e93d8eabf3",
    "auf": "b4251d66915b90e1fb917a1e6de880a0d3b9ae0b",
}

# The two documents the record derives rather than quotes. The laws are derived from the published specification at
# its writer commit, so that commit is a read and not a pin: a new commit to the PDF re-grades the six line reads.
# The root document is not in this repository and is not vendored, so its figures are derived under --net from the
# object route the record prints, and the offline run grades the shape of what the record prints.
LAW_CLONE = "auf-papers"
LAW_PDF_PATH = "papers-2026-10-12/laws-of-sentience-and-sapience-specification.pdf"
LAW_LAYER = "src/spec-bundle.txt"
LAW_NEEDLE = "Thou shall not"
LAW_HEAD = "## ⚖️ The six laws of sentience and sapience"
LAW_SPACE_ROUTE = "https://huggingface.co/spaces/wpwakanda/laws-of-sentience"
ROOT_HEAD = "### The root the owner named on 2026-12-17"
ROOT_URL = "https://s3.cubbit.eu/afrusanikaba/AfrUsanikaba.pdf"
ROOT_WORDS = ("Ifá", "Abimbola", "broken world", "sentience", "sapience")

# Every line the record cites by number, with the needle that has to be on it. REFCOUNT grades the same table in
# the other direction: every `path:line` token the record prints has to be covered by an entry here.
CITATIONS = [
    {"id": "OM-README-subtitle", "clone": "openmeshwork", "path": "README.md", "commit": PINS["openmeshwork"],
     "lo": 3, "hi": 4, "needle": "carried as the Wakanda 6.0 generation"},
    {"id": "OM-README-nodes", "clone": "openmeshwork", "path": "README.md", "commit": PINS["openmeshwork"],
     "lo": 42, "hi": 43, "needle": "Mesh Nodes: 147 active"},
    {"id": "OM-README-ladder-gap", "clone": "openmeshwork", "path": "README.md", "commit": PINS["openmeshwork"],
     "lo": 61, "hi": 64, "needle": "no Wave 6 rung"},
    {"id": "OM-README-progenitor", "clone": "openmeshwork", "path": "README.md", "commit": PINS["openmeshwork"],
     "lo": 106, "hi": 112, "needle": "1,002 Q3 Trainer brains"},
    {"id": "OM-STATUS-OM4", "clone": "openmeshwork", "path": "STATUS.md", "commit": PINS["openmeshwork"],
     "lo": 50, "hi": 50, "needle": "OM-4"},
    {"id": "OM-LINEAGE-stale-tip", "clone": "openmeshwork", "path": "LINEAGE.md", "commit": PINS["openmeshwork"],
     "lo": 20, "hi": 20, "needle": "81421ea4eef0ff93321d056a754fb1761db3cfc8"},
    {"id": "OM-LINEAGE-6row", "clone": "openmeshwork", "path": "LINEAGE.md", "commit": PINS["openmeshwork"],
     "lo": 21, "hi": 21, "needle": "this repository"},
    {"id": "OM-LINEAGE-not-named", "clone": "openmeshwork", "path": "LINEAGE.md", "commit": PINS["openmeshwork"],
     "lo": 29, "hi": 29, "needle": "It is not named `wakanda-tech-6.0`"},
    {"id": "OM-WAVE6-social-layer", "clone": "openmeshwork", "path": "WAVE-6.md", "commit": PINS["openmeshwork"],
     "lo": 142, "hi": 142, "needle": "It is the social layer above it"},
    {"id": "AEV-README-consensus", "clone": "aevcoin", "path": "README.md", "commit": PINS["aevcoin"],
     "lo": 20, "hi": 20, "needle": "Proof-of-Coherence"},
    {"id": "AEV-README-odu", "clone": "aevcoin", "path": "README.md", "commit": PINS["aevcoin"],
     "lo": 23, "hi": 23, "needle": "256 coordinates"},
    {"id": "AEV-README-one-sentence", "clone": "aevcoin", "path": "README.md", "commit": PINS["aevcoin"],
     "lo": 25, "hi": 27, "needle": "credential denominated in"},
    {"id": "AEV-README-relationships", "clone": "aevcoin", "path": "README.md", "commit": PINS["aevcoin"],
     "lo": 53, "hi": 98, "needle": "## Relationship to the rest of the estate"},
    {"id": "AEV-README-csr", "clone": "aevcoin", "path": "README.md", "commit": PINS["aevcoin"],
     "lo": 87, "hi": 89, "needle": ".aevGR"},
    {"id": "AEV-README-license", "clone": "aevcoin", "path": "README.md", "commit": PINS["aevcoin"],
     "lo": 120, "hi": 120, "needle": "CC BY 4.0"},
    {"id": "PHI-LINEAGE-root", "clone": "philosophy", "path": "LINEAGE.md", "commit": PINS["philosophy"],
     "lo": 8, "hi": 12, "needle": "Ifá cosmology is the primary root"},
    {"id": "PHI-PAPER-direction", "clone": "philosophy", "path": "papers/01_quantum_substrate_fallacy/paper.md",
     "commit": PINS["philosophy"], "lo": 186, "hi": 186, "needle": "The direction is stated once, on 2026-12-12"},
    {"id": "PHI-ATTRIBUTION-limit", "clone": "philosophy", "path": "ATTRIBUTION.md", "commit": PINS["philosophy"],
     "lo": 11, "hi": 11, "needle": "this estate's invention"},
    {"id": "AUF-ABIMBOLA-1976", "clone": "auf", "path": "lebombo_to_ifa_paper_outline.md", "commit": PINS["auf"],
     "lo": 576, "hi": 576, "needle": "Ifá: An Exposition of Ifá Literary Corpus"},
    {"id": "AUF-ASA-SOURCE", "clone": "auf", "path": "ARCHITECTURE_UNIFIED_LAYERS.md", "commit": PINS["auf"],
     "lo": 54, "hi": 54, "needle": "Asa-Genesis"},
    {"id": "AUF-LEBOMBO-ORIGIN", "clone": "auf", "path": "lebombo_to_ifa_paper_outline.md", "commit": PINS["auf"],
     "lo": 23, "hi": 25, "needle": "originate in sub-Saharan AfrUsaniK'ba"},
    {"id": "AUF-LEBOMBO-256", "clone": "auf", "path": "lebombo_to_ifa_paper_outline.md", "commit": PINS["auf"],
     "lo": 32, "hi": 37, "needle": "implements a 256-state binary address space"},
    {"id": "QWS-LADDER-65", "clone": "qws", "path": "WAVE-LADDER.md", "commit": PINS["qws"],
     "lo": 218, "hi": 218, "needle": "### Wave 6.5"},
    {"id": "W5-README-skip", "clone": "5.0", "path": "README.md", "commit": None,
     "lo": 21, "hi": 21, "needle": "Wave 6.5 (the Third Computational Paradigm, emmanum"},
    {"id": "W5-README-nograde", "clone": "5.0", "path": "README.md", "commit": None,
     "lo": 46, "hi": 51, "needle": "No grade above Wave 2 is published"},
    {"id": "W5-README-exclusion", "clone": "5.0", "path": "README.md", "commit": None,
     "lo": 103, "hi": 104, "needle": "enforceable exclusion"},
]

# The three files the record pins by byte count and SHA-256.
PINNED = [
    {"id": "opensi-DESIGNATION", "clone": "opensi", "path": "DESIGNATION.md", "commit": PINS["opensi"]},
    {"id": "thermics-CONDITIONS", "clone": "thermics", "path": "CONDITIONS.md", "commit": PINS["thermics"]},
    {"id": "qws-WAVE-LADDER", "clone": "qws", "path": "WAVE-LADDER.md", "commit": PINS["qws"]},
]

# What the record has to state about the Ifá passage and about the third party it names.
IFA_REQUIRED = [
    "printed as this record's prose and attributed to Wande Abimbola",
    "ISBN 9780965973908",
    "AIM Books, 1997",
    "No endorsement, and no outreach",
    "no outreach has been made to him",
    "no date for one is stated",
    "The direction of derivation",
    "are not this author's work or this estate's",
]
IFA_FORBIDDEN = [
    r"\boutreach[^\n]{0,40}\b(?:20[0-9]{2}|January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\b",
    r"\bAbimbola[^\n]{0,60}\bendorsed\b",
    r"\bhas agreed to\b",
]

# What the record has to state about the root document it names. The five zero counts are derived from ROOT_WORDS
# rather than typed, so a word added to the tuple has to be stated in the record too.
ROOT_REQUIRED = [
    ROOT_HEAD,
    ROOT_URL,
    "**It is precedence for the term, and not a source for the four principles.**",
    "AfrUsanikaba: A Linguistic Analysis of African Unity Through Indigenous Grammatical Frameworks",
    "Ifá O Dídà Ni Agbayé — IFA Will Mend the World",
    "`ARCHITECTURE_UNIFIED_LAYERS.md:54`",
    "read from the estate's copy of the book",
    "expired at 2026-12-13T22:26:56Z",
]
ROOT_ZERO = ['0 occurrences of "%s"' % ROOT_WORDS[0]] + ['0 of "%s"' % w for w in ROOT_WORDS[1:]]

# The route the owner supplied carried a presigned query. A published record names the object route and not that
# query, so each of its parameters is a finding wherever it appears.
ROOT_FORBIDDEN = ["X-Amz-Algorithm", "X-Amz-Credential", "X-Amz-Date", "X-Amz-Expires", "X-Amz-Signature",
                  "X-Amz-SignedHeaders", "aws4_request", "response-content-disposition"]

# The framing this record does not carry. The owner ruled on 2026-12-17 that a public record must not imply the
# root statement is uncertain, so each of these phrases is a finding wherever it appears, compared lowercased.
FRAMING_FORBIDDEN = ["its wording is not verified", "has not checked those four bullets",
                     "read as a summary of the book", "does not present them as a quotation"]

PRIVACY_FORBIDDEN = [".env", "hf-netrc", "password", "ghp_", "github_pat_", "Bearer ", "AKIA", "-----BEGIN"]

CELLS = ["MANIFEST", "CITATIONS", "REFCOUNT", "WAVE", "ABSENCE", "IFASTATUS", "LAWS", "ROOTDOC", "PIN", "PRIVACY",
         "LICENCES", "LINEAGE", "NET"]

CITE_TOKEN = re.compile(r"`([A-Za-z0-9_./-]+\.(?:md|csv|py|bib|json|svg)):(\d+)(?:-(\d+))?`")
BYTES_SHA = re.compile(r"([\d,]+)\s*bytes,\s*SHA-256\s*`([0-9a-f]{64})`")
LONG_HEX = re.compile(r"\b[0-9a-f]{65,}\b")
HEX64 = re.compile(r"\b[0-9a-f]{64}\b")
LAW_TOKEN = re.compile(r"`" + re.escape(LAW_LAYER) + r":(\d+)(?:-(\d+))?`")
BYTES_RE = re.compile(r"([\d,]+) bytes")
PAGES_RE = re.compile(r"(\d+) pages")


# -------------------------------------------------------------------------------- the reads

def git(clone, *args):
    """One git read in one clone. Returns (rc, output) with stderr carried in the output so a failure names itself.

    The output is stripped, which is right for a sha and wrong for a digest: use git_bytes for anything whose
    bytes are the subject.
    """
    path = os.path.join(SCRATCH, CLONES[clone])
    if not os.path.isdir(os.path.join(path, ".git")):
        return 127, "no clone at %s" % path
    proc = subprocess.run(["git", "-C", path] + list(args), capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def git_bytes(clone, *args):
    """The raw stdout bytes of one git read, unstripped. Returns (bytes, reason)."""
    path = os.path.join(SCRATCH, CLONES[clone])
    if not os.path.isdir(os.path.join(path, ".git")):
        return None, "no clone at %s" % path
    proc = subprocess.run(["git", "-C", path] + list(args), capture_output=True)
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr).decode("utf-8", "replace").strip()
    return proc.stdout, ""


def blob(clone, commit, path):
    """The bytes of one path at one commit, as the object holds them."""
    return git_bytes(clone, "show", "%s:%s" % (commit, path))


def size_of(clone, commit, path):
    rc, out = git(clone, "cat-file", "-s", "%s:%s" % (commit, path))
    return (int(out), "") if rc == 0 and out.isdigit() else (None, "" if rc == 0 else out)


def is_sha(value):
    return bool(value) and len(value) == 40 and re.match(r"^[0-9a-f]+$", value)


def collect(opts):
    """Every read the cells grade, taken once. A mutant receives this dict and edits a copy of it."""
    reads = {}
    reads["readme"] = open(README_PATH, encoding="utf-8").read() if os.path.isfile(README_PATH) else ""
    reads["manifest"] = list(MANIFEST)
    reads["citations"] = [dict(e) for e in CITATIONS]

    proc = subprocess.run(["git", "-C", HERE, "remote", "get-url", "origin"], capture_output=True, text=True)
    reads["this_remote"] = (proc.stdout + proc.stderr).strip()
    proc = subprocess.run(["git", "-C", HERE, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True)
    reads["this_branch"] = (proc.stdout + proc.stderr).strip()
    proc = subprocess.run(["git", "-C", HERE, "ls-files"], capture_output=True, text=True)
    reads["tracked"] = [l.strip() for l in proc.stdout.split("\n") if l.strip()]

    lineage = {}
    for gen in ("3.0", "4.0", "5.0"):
        _, head_msg = git(gen, "rev-parse", "HEAD")
        head = head_msg if is_sha(head_msg) else ""
        _, writer_msg = git(gen, "rev-list", "-1", "HEAD", "--", "README.md")
        writer = writer_msg if is_sha(writer_msg) else ""
        if opts.get("net"):
            remote_read, remote_args = "ls-remote origin refs/heads/main", ("ls-remote", "origin", "refs/heads/main")
        else:
            remote_read, remote_args = "refs/remotes/origin/main", ("rev-parse", "refs/remotes/origin/main")
        _, remote_msg = git(gen, *remote_args)
        remote = remote_msg.split()[0] if remote_msg.split() else ""
        remote = remote if is_sha(remote) else ""
        size = size_of(gen, head, "README.md")[0] if head else None
        reason = "" if head else (head_msg or "no HEAD")
        if not remote:
            reason = (reason + "; " if reason else "") + "the remote tip could not be read by %s" % remote_read
        lineage[gen] = {"head": head or None, "writer": writer or None, "remote": remote or None,
                        "bytes": size, "reason": reason, "remote_read": remote_read}
    reads["lineage"] = lineage

    csv_path = os.path.join(SCRATCH, "hf-aevov", "instruments", "wave_ladder.csv")
    rows = []
    if os.path.isfile(csv_path):
        with open(csv_path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    reads["wave_csv"], reads["wave_csv_path"] = rows, csv_path

    reads["absence"] = absence_count()

    reads["law"] = law_read()
    reads["rootdoc"] = root_read(opts)

    pins = {}
    for entry in PINNED:
        raw, reason = blob(entry["clone"], entry["commit"], entry["path"])
        size, size_reason = size_of(entry["clone"], entry["commit"], entry["path"])
        pins[entry["id"]] = {"bytes": size, "commit": entry["commit"],
                             "sha": hashlib.sha256(raw).hexdigest() if raw is not None else None,
                             "reason": reason or size_reason}
    reads["pins"] = pins

    licences = {}
    for clone in ("aevcoin", "openmeshwork"):
        raw, _ = blob(clone, PINS[clone], "LICENSE")
        licences[clone] = raw.decode("utf-8", "replace").split("\n")[0] if raw else ""
    reads["licences"] = licences

    reads["listing"] = None
    if opts.get("net"):
        proc = subprocess.run(["gh", "repo", "list", "aevov", "--limit", "300"], capture_output=True, text=True)
        reads["listing"] = [l.split("\t")[0].strip() for l in proc.stdout.split("\n") if l.strip()]
    return reads


def absence_count():
    """Files in each of the two clones that carry the other's name. A count, so a mutant can raise it in memory."""
    out = {"om_files": 0, "aev_files": 0, "om_hits_aevcoin": 0, "om_hits_waterchain": 0,
           "aev_hits_meshwork": 0, "aev_hits_openmeshwork": 0, "reason": ""}
    for clone, needles, key in (("openmeshwork", ("aevcoin", "waterchain"), "om"),
                                ("aevcoin", ("meshwork", "openmeshwork"), "aev")):
        path = os.path.join(SCRATCH, CLONES[clone])
        if not os.path.isdir(path):
            out["reason"] = out["reason"] or "no clone at %s" % path
            continue
        n = 0
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
            for f in files:
                if not f.endswith((".md", ".py", ".bib", ".json")):
                    continue
                n += 1
                try:
                    text = open(os.path.join(root, f), encoding="utf-8", errors="replace").read().lower()
                except OSError:
                    continue
                for needle in needles:
                    if needle in text:
                        out["%s_hits_%s" % (key, needle)] += 1
        out["%s_files" % key] = n
    return out


def pdf_pages(raw):
    """The page count of one PDF. pdfinfo takes a path and not stdin, so the bytes go to a temp file under TMPDIR
    and are removed in the same call; nothing is written beside a clone."""
    fd, path = tempfile.mkstemp(prefix="w6-pages-", suffix=".pdf")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
        proc = subprocess.run(["pdfinfo", path], capture_output=True, text=True)
        m = re.search(r"^Pages:\s+(\d+)\s*$", proc.stdout, re.MULTILINE)
        return int(m.group(1)) if m else None
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        os.unlink(path)


def law_read():
    """The six laws as the published specification states them.

    The writer commit of the PDF is a read, not a pin, so a later commit to that path re-grades the six line reads
    the record prints. The text layer is derived by piping the blob to pdftotext, which reads stdin and writes
    stdout, so no temp file is involved. A host without pdftotext returns a reason and the cell reports it.
    """
    out = {"commit": None, "pdf_bytes": None, "layer_bytes": None, "layer_sha": None, "pages": None,
           "laws": [], "reason": ""}
    rc, commit = git(LAW_CLONE, "rev-list", "-1", "HEAD", "--", LAW_PDF_PATH)
    if rc != 0 or not is_sha(commit):
        out["reason"] = commit or "the writer commit of %s could not be read" % LAW_PDF_PATH
        return out
    out["commit"] = commit
    raw, reason = blob(LAW_CLONE, commit, LAW_PDF_PATH)
    if raw is None:
        out["reason"] = reason or "%s could not be read at %s" % (LAW_PDF_PATH, commit[:12])
        return out
    out["pdf_bytes"] = len(raw)
    proc = subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw, capture_output=True)
    if proc.returncode != 0:
        out["reason"] = "pdftotext could not read the specification: %s" % (
            proc.stderr.decode("utf-8", "replace").strip()[:120] or "no stderr")
        return out
    layer = proc.stdout
    out["layer_bytes"] = len(layer)
    out["layer_sha"] = hashlib.sha256(layer).hexdigest()
    out["pages"] = pdf_pages(raw)
    lines = layer.decode("utf-8", "replace").split("\n")
    for i, line in enumerate(lines):
        if LAW_NEEDLE not in line:
            continue
        buf, end = [], None
        for j in range(i, len(lines)):
            buf.append(lines[j].strip())
            if re.sub(r"\s+", " ", " ".join(buf)).endswith("."):
                end = j + 1
                break
        out["laws"].append({"start": i + 1, "end": end, "text": re.sub(r"\s+", " ", " ".join(buf))})
    if not out["laws"]:
        out["reason"] = "no line of the text layer carries %r" % LAW_NEEDLE
    return out


def root_read(opts):
    """The root document the record names, fetched from the object route under --net. Offline this returns an
    unfetched dict and the cell grades the shape of what the record prints instead of its figures."""
    out = {"fetched": False, "status": None, "bytes": None, "sha": None, "pages": None, "words": None, "reason": ""}
    if not opts.get("net"):
        return out
    try:
        with urllib.request.urlopen(ROOT_URL, timeout=60) as resp:
            out["status"] = resp.getcode()
            raw = resp.read()
    except OSError as exc:
        out["reason"] = "%s while reading %s" % (type(exc).__name__, ROOT_URL)
        return out
    out["fetched"] = True
    out["bytes"] = len(raw)
    out["sha"] = hashlib.sha256(raw).hexdigest()
    out["pages"] = pdf_pages(raw)
    proc = subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw, capture_output=True)
    if proc.returncode != 0:
        out["reason"] = "pdftotext could not read the root document: %s" % (
            proc.stderr.decode("utf-8", "replace").strip()[:120] or "no stderr")
        return out
    layer = proc.stdout.decode("utf-8", "replace")
    out["words"] = {w: layer.count(w) for w in ROOT_WORDS}
    return out


# -------------------------------------------------------------------------------- the table parsers

def strip_md(cell):
    return cell.strip().replace("**", "").strip()


def section(text, head):
    """The text from one heading up to the next level-two heading, or "" when the heading is absent. A section is
    the region a figure belongs to, so a cell grades a figure inside the region that carries the claim."""
    i = text.find(head)
    if i < 0:
        return ""
    j = text.find("\n## ", i + len(head))
    return text[i:] if j < 0 else text[i:j]


def table_rows(readme, header_start):
    """The data rows of the markdown table whose header line starts with `header_start`."""
    lines = readme.split("\n")
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith(header_start):
            i += 2
            out = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                out.append([strip_md(c) for c in lines[i].strip().strip("|").split("|")])
                i += 1
            return out
        i += 1
    return []


# -------------------------------------------------------------------------------- the cells

def cell_MANIFEST(reads):
    f = []
    tracked, want = sorted(reads["tracked"]), sorted(reads["manifest"])
    if tracked != want:
        f.append("the tracked path set is %s and the manifest is %s" % (tracked, want))
    if not (reads["this_remote"].endswith(REPO) or reads["this_remote"].endswith(REPO + ".git")):
        f.append("the remote is %r and not %s" % (reads["this_remote"], REPO))
    if reads["this_branch"] != BRANCH:
        f.append("the branch is %r and not %s" % (reads["this_branch"], BRANCH))
    return f


def cell_CITATIONS(reads):
    f = []
    for entry in reads["citations"]:
        clone, path, commit = entry["clone"], entry["path"], entry["commit"]
        if commit is None:
            live = reads["lineage"].get(clone, {})
            commit = live.get("head")
            if not commit:
                f.append("%s: the live tip of %s could not be read (%s)" % (entry["id"], clone, live.get("reason")))
                continue
        raw, reason = blob(clone, commit, path)
        if raw is None:
            f.append("%s: %s at %s could not be read: %s" % (entry["id"], path, commit[:12], reason))
            continue
        lines = raw.decode("utf-8", "replace").split("\n")
        if entry["hi"] > len(lines):
            f.append("%s: %s has %d lines and the citation names %d" % (entry["id"], path, len(lines), entry["hi"]))
            continue
        # The slice is whitespace-normalised because a cited sentence is wrapped across the lines the record
        # names, and a needle that spans that wrap is the sentence the record quotes.
        joined = re.sub(r"\s+", " ", "\n".join(lines[entry["lo"] - 1:entry["hi"]]))
        if entry["needle"] not in joined:
            f.append("%s: line %d-%d of %s at %s does not carry %r"
                     % (entry["id"], entry["lo"], entry["hi"], path, commit[:12], entry["needle"]))
    return f


def cell_REFCount(reads):
    f = []
    covered = [(e["path"].split("/")[-1], e["lo"], e["hi"]) for e in reads["citations"]]
    tokens = CITE_TOKEN.findall(reads["readme"])
    if not tokens:
        f.append("the record carries no `path:line` token at all, which reads as 0 citations graded")
    for path, lo, hi in tokens:
        base, a, b = path.split("/")[-1], int(lo), int(hi or lo)
        if not any(c[0] == base and a >= c[1] and b <= c[2] for c in covered):
            f.append("`%s:%s` is printed in the record and no citation entry covers it" % (base, lo))
    return f


def cell_WAVE(reads):
    f = []
    rows = reads["wave_csv"]
    if len(rows) != 7:
        f.append("the instrument at %s carries %d rows and the record's table carries 7"
                 % (reads["wave_csv_path"], len(rows)))
        return f
    table = table_rows(reads["readme"], "| Wave | Name | Era | Tagline | R | Formal criterion |")
    if len(table) != 7:
        f.append("the record's wave table carries %d data rows and not 7" % len(table))
        return f
    for row, src in zip(table, rows):
        want = [src[k] for k in ("wave", "name", "era", "tagline", "order_parameter", "formal_criterion")]
        if row[:6] != want:
            f.append("wave %s: the record reads %s and the instrument reads %s" % (src["wave"], row[:6], want))
    src6 = rows[5]
    fields = table_rows(reads["readme"], "| Field | Row 6 |")
    if len(fields) != len(src6):
        f.append("the Wave 6 field table carries %d rows and the instrument's header carries %d columns"
                 % (len(fields), len(src6)))
    for pair in fields:
        key = pair[0]
        if key not in src6:
            f.append("the field table names a column the instrument does not carry: %r" % key)
        elif pair[1] != src6[key]:
            f.append("field %s: the record reads %r and the instrument reads %r" % (key, pair[1], src6[key]))
    return f


def cell_ABSENCE(reads):
    f = []
    a = reads["absence"]
    if a["reason"]:
        f.append("the absence read could not be taken: %s" % a["reason"])
    for key in ("om_hits_aevcoin", "om_hits_waterchain", "aev_hits_meshwork", "aev_hits_openmeshwork"):
        if a[key] != 0:
            f.append("the codependency's absence is stated as 0 and the read returns %s = %d" % (key, a[key]))
    if "0 files containing" not in reads["readme"]:
        f.append("the record does not state the absence count it claims")
    return f


def cell_IFASTATUS(reads):
    f = []
    text = reads["readme"]
    for needle in IFA_REQUIRED:
        if needle not in text:
            f.append("the record does not carry %r" % needle)
    for pattern in IFA_FORBIDDEN:
        m = re.search(pattern, text)
        if m:
            f.append("the record carries a claim the bounds forbid: %r" % m.group(0)[:80])
    low = text.lower()
    for phrase in FRAMING_FORBIDDEN:
        if phrase in low:
            f.append("the record carries %r, which states the root as uncertain in a published record" % phrase)
    fences = text.count("```text")
    if fences != 1:
        f.append("the supplied passage is fenced %d times and has to be fenced exactly once, so its status is "
                 "visible from its formatting" % fences)
    return f


def cell_LAWS(reads):
    f = []
    text = reads["readme"]
    law = reads["law"]
    if law["reason"]:
        f.append("the laws read could not be taken: %s" % law["reason"])
        return f
    if LAW_HEAD not in text:
        f.append("the record carries no heading %r for the six laws" % LAW_HEAD)
    if len(law["laws"]) != 6:
        f.append("the specification's text layer carries %d laws and the record states six" % len(law["laws"]))
    if law["commit"] not in text:
        f.append("the record does not name the writer commit %s the six laws are derived from" % law["commit"][:12])
    if LAW_SPACE_ROUTE not in text:
        f.append("the record does not name the readable surface %s" % LAW_SPACE_ROUTE)
    if LAW_LAYER not in text:
        f.append("the record does not name the text layer %s its line reads name" % LAW_LAYER)
    if law["layer_bytes"] is not None and "{:,}".format(law["layer_bytes"]) not in text:
        f.append("the text layer reads %s bytes and the record does not print that"
                 % "{:,}".format(law["layer_bytes"]))
    if law["layer_sha"] and law["layer_sha"] not in text:
        f.append("the record does not print the text layer's SHA-256 %s" % law["layer_sha"][:16])
    if law["pages"] is not None and "%d pages" % law["pages"] not in text:
        f.append("the specification reads %d pages and the record does not print that" % law["pages"])
    derived = [(l["start"], l["end"]) for l in law["laws"]]
    if any(end is None for _, end in derived):
        f.append("a law's text layer read does not close on a sentence end")
    printed = [(int(a), int(b or a)) for a, b in LAW_TOKEN.findall(text)]
    if printed != derived:
        f.append("the record's line reads are %s and the derived reads are %s" % (printed, derived))
    norm = re.sub(r"\s+", " ", text)
    for l in law["laws"]:
        if l["text"] and l["text"] not in norm:
            f.append("the law at lines %s-%d is not printed as the specification states it"
                     % (l["start"], l["end"]))
    return f


def cell_ROOTDOC(reads):
    f = []
    text = reads["readme"]
    sec = section(text, ROOT_HEAD)
    if not sec:
        f.append("the record carries no section %r" % ROOT_HEAD)
        return f
    # The needles are matched against the section with its line wraps collapsed, because a quoted title and a
    # stated count are one sentence in the record and are wrapped across two lines in the file.
    secn = re.sub(r"\s+", " ", sec)
    for needle in ROOT_REQUIRED:
        if needle not in secn:
            f.append("the root section does not carry %r" % needle)
    for needle in ROOT_ZERO:
        if needle not in secn:
            f.append("the root section does not state the zero count %r" % needle)
    for needle in ROOT_FORBIDDEN:
        if needle in text:
            f.append("the record carries the presigned query parameter %r and a published record does not" % needle)
    digests = HEX64.findall(sec)
    if len(digests) != 1:
        f.append("the root section prints %d SHA-256 digests and it names one document" % len(digests))
    sizes = [int(b.replace(",", "")) for b in BYTES_RE.findall(sec)]
    if len(sizes) != 1 or sizes[0] <= 0:
        f.append("the root section prints %d byte counts and it names one document" % len(sizes))
    pages = PAGES_RE.findall(sec)
    if len(pages) != 1:
        f.append("the root section prints %d page counts and it names one document" % len(pages))
    root = reads["rootdoc"]
    if not root["fetched"]:
        if root["reason"]:
            f.append("the root document could not be read: %s" % root["reason"])
        return f
    if root["status"] != 200:
        f.append("the object route answered %s and the record states 200" % root["status"])
    if "{:,}".format(root["bytes"]) not in secn:
        f.append("the root document reads %s bytes and the section does not print that"
                 % "{:,}".format(root["bytes"]))
    if root["sha"] not in secn:
        f.append("the root document's SHA-256 is %s and the section does not print that" % root["sha"][:16])
    if root["pages"] is not None and "%d pages" % root["pages"] not in secn:
        f.append("the root document reads %d pages and the section does not print that" % root["pages"])
    if not root["words"]:
        f.append("the root document's word counts could not be read: %s" % (root["reason"] or "no read"))
    else:
        for word, n in root["words"].items():
            if n != 0:
                f.append("the root document carries %d occurrences of %r and the section states 0" % (word, n))
    return f


def cell_PIN(reads):
    f = []
    printed = {(int(b.replace(",", "")), s) for b, s in BYTES_SHA.findall(reads["readme"])}
    unread = [e["id"] for e in PINNED if reads["pins"][e["id"]]["bytes"] is None]
    if unread:
        f.append("the pinned files could not be read: %s" % ", ".join(unread))
    recomputed = {(reads["pins"][e["id"]]["bytes"], reads["pins"][e["id"]]["sha"]) for e in PINNED
                  if reads["pins"][e["id"]]["bytes"] is not None}
    if len(printed) != len(PINNED):
        f.append("the record prints %d (bytes, SHA-256) pairs and it pins %d files" % (len(printed), len(PINNED)))
    for pair in sorted(printed - recomputed):
        f.append("the record prints %d bytes / %s and no pinned file reads that" % pair)
    for pair in sorted(recomputed - printed):
        f.append("the read returns %d bytes / %s and the record does not print it" % pair)
    for e in PINNED:
        if e["commit"] not in reads["readme"]:
            f.append("the record does not name the commit it pins %s at" % e["id"])
    return f


def cell_PRIVACY(reads):
    f = []
    low = reads["readme"].lower()
    for needle in PRIVACY_FORBIDDEN:
        if needle.lower() in low:
            f.append("the record carries %r and a published record does not carry it" % needle)
    for m in LONG_HEX.finditer(reads["readme"]):
        f.append("the record carries a %d-character hex string, which is neither a commit nor a SHA-256"
                 % len(m.group(0)))
    return f


def cell_LINEAGE(reads):
    f = []
    text = reads["readme"]
    table = table_rows(text, "| Generation | Route |")
    if len(table) != 4:
        f.append("the lineage table carries %d data rows and not 4" % len(table))
    for row in table:
        gen = row[0] if row else ""
        if gen not in ("3.0", "4.0", "5.0"):
            continue
        live = reads["lineage"][gen]
        if live["head"] is None or live["writer"] != live["head"] or live["remote"] != live["head"]:
            f.append("%s: the three reads do not agree (%s)" % (gen, live))
            continue
        tip = row[3].strip("`") if len(row) > 3 else ""
        if tip != live["head"]:
            f.append("%s: the record's tip %s and the live read %s" % (gen, tip, live["head"]))
        want_bytes = "{:,}".format(live["bytes"]) if live["bytes"] is not None else "?"
        if len(row) > 2 and row[2] != want_bytes:
            f.append("%s: the record's README bytes %s and the live read %s" % (gen, row[2], want_bytes))
    if "81421ea4eef0ff93321d056a754fb1761db3cfc8" not in text:
        f.append("the record does not name the stale 5.0 tip it corrects")
    return f


def cell_NET(reads):
    if reads["listing"] is None:
        return []
    f = []
    series = sorted(r for r in reads["listing"] if r.startswith("aevov/wakanda-tech-"))
    want = ["aevov/wakanda-tech-3.0", "aevov/wakanda-tech-4.0", "aevov/wakanda-tech-5.0", "aevov/wakanda-tech-6.0"]
    if series != want:
        f.append("the series listing reads %s and the record states %s" % (series, want))
    if any("7.0" in r for r in series):
        f.append("the listing carries a 7.0 archive and the record states none exists")
    return f


def cell_LICENCES(reads):
    f = []
    text = reads["readme"]
    terms = {c: reads["licences"].get(c, "") for c in ("aevcoin", "openmeshwork")}
    for clone, term in terms.items():
        if not term:
            f.append("the LICENSE at %s could not be read, so the record's licence sentence is ungraded" % clone)
        elif term not in text:
            f.append("the record does not carry the header %s's LICENSE opens with: %r" % (clone, term))
    if len(set(t for t in terms.values() if t)) != 1:
        f.append("the two LICENSE files do not open with one string: %s" % terms)
    return f


CELL_FN = {"MANIFEST": cell_MANIFEST, "CITATIONS": cell_CITATIONS, "REFCOUNT": cell_REFCount, "WAVE": cell_WAVE,
           "ABSENCE": cell_ABSENCE, "IFASTATUS": cell_IFASTATUS, "LAWS": cell_LAWS, "ROOTDOC": cell_ROOTDOC,
           "PIN": cell_PIN, "PRIVACY": cell_PRIVACY, "LICENCES": cell_LICENCES, "LINEAGE": cell_LINEAGE,
           "NET": cell_NET}


# -------------------------------------------------------------------------------- the mutants

def replace_once(text, old, new):
    return text.replace(old, new, 1) if text.count(old) == 1 else None


def append(text, extra):
    return text + "\n" + extra


def break_first_char(value):
    """One character of a read changed at its front, so a quote or a tip stops equalling the string it quotes."""
    first = value[0]
    changed = str((int(first) + 1) % 10) if first.isdigit() else ("A" if first != "A" else "B")
    return changed + value[1:]


def _break_law_line(text):
    """One digit of the record's first printed law line read moved, so that read stops equalling the derivation."""
    m = LAW_TOKEN.search(text)
    if not m:
        return text
    token = m.group(0)
    return text.replace(token, token.replace(m.group(1), break_first_char(m.group(1)), 1), 1)


def _drop_root_digest(text):
    """The one SHA-256 in the root section removed, so the record prints no digest for the document it names."""
    m = HEX64.search(section(text, ROOT_HEAD))
    return text.replace(m.group(0), "", 1) if m else text


# Each mutant names the cell it grades and the edit it makes. An edit is either a (old, new) pair applied once to
# the record's text, a callable over the record's text, a callable over the listing, or a change to a read.
MUTANTS = [
    ("one path removed from the manifest", "MANIFEST", "manifest", ["README.md"]),
    ("one character of a cited needle moved", "CITATIONS", "needle",
     ("OM-README-nodes", "Mesh Nodes: 147 active", "Mesh Nodes: 147 activex")),
    ("an uncited path:line token added to the record", "REFCOUNT", "readme_fn",
     lambda t: append(t, "`check_repo.py:999`")),
    ("one character of the Wave 6 tagline moved", "WAVE", "wave_field", ("6", "tagline")),
    ("a synthetic hit raised in the absence count", "ABSENCE", "absence", ("aev_hits_meshwork", 1)),
    ("the root statement's prose clause deleted from the record", "IFASTATUS", "readme",
     ("printed as this record's prose and attributed to Wande Abimbola", "")),
    ("a doubt-casting framing appended to the record", "IFASTATUS", "readme_fn",
     lambda t: append(t, "Its wording is not verified.")),
    ("the derived writer commit the record names moved", "LAWS", "laws_commit", None),
    ("one digit of a printed law line read moved", "LAWS", "readme_fn", _break_law_line),
    ("the root document's digest removed from the record", "ROOTDOC", "readme_fn", _drop_root_digest),
    ("one hex digit of a printed digest moved", "PIN", "digest_pin", "opensi-DESIGNATION"),
    ("a credential route appended to the record", "PRIVACY", "readme_fn", lambda t: append(t, "See .env")),
    ("one character of the quoted licence header moved", "LICENCES", "licence_quote", "openmeshwork"),
    ("one hex digit of a lineage tip moved", "LINEAGE", "lineage_tip", "5.0"),
    ("a 7.0 archive added to the series listing", "NET", "listing_fn",
     lambda l: (l or []) + ["aevov/wakanda-tech-7.0"]),
]


def apply_mutant(reads, kind, payload):
    """Return the mutated reads, or None when the edit does not match its subject exactly once."""
    reads = dict(reads)
    text = reads["readme"]
    mutated = None
    if kind == "manifest":
        reads["manifest"] = list(payload)
    elif kind == "needle":
        cid, old, new = payload
        hits = sum(1 for e in reads["citations"] if e["id"] == cid)
        if hits != 1:
            return None
        reads["citations"] = [dict(e, needle=new) if e["id"] == cid else e for e in reads["citations"]]
    elif kind == "readme":
        old, new = payload
        mutated = replace_once(text, old, new)
        if mutated is None:
            return None
    elif kind == "readme_fn":
        mutated = payload(text)
        if mutated == text:
            return None
    elif kind == "licence_quote":
        term = reads["licences"].get(payload, "")
        if not term or text.count(term) != 1:
            return None
        mutated = text.replace(term, break_first_char(term), 1)
    elif kind == "digest_pin":
        sha = reads["pins"].get(payload, {}).get("sha")
        if not sha or sha not in text:
            return None
        mutated = text.replace(sha, break_first_char(sha), 1)
    elif kind == "laws_commit":
        commit = reads["law"].get("commit")
        if not commit or text.count(commit) != 1:
            return None
        mutated = text.replace(commit, break_first_char(commit), 1)
    elif kind == "wave_field":
        wave, column = payload
        rows = [r for r in reads["wave_csv"] if r["wave"] == wave]
        value = rows[0][column] if len(rows) == 1 else ""
        if not value or value not in text:
            return None
        mutated = text.replace(value, break_first_char(value), 1)
    elif kind == "lineage_tip":
        head = reads["lineage"].get(payload, {}).get("head")
        if not head:
            return None
        lines = text.split("\n")
        hits = 0
        for i, line in enumerate(lines):
            if line.startswith("| %s |" % payload) and head in line:
                lines[i] = line.replace(head, break_first_char(head), 1)
                hits += 1
        if hits != 1:
            return None
        mutated = "\n".join(lines)
    elif kind == "absence":
        key, value = payload
        reads["absence"] = dict(reads["absence"], **{key: value})
    elif kind == "listing_fn":
        listing = payload(reads["listing"])
        if listing == reads["listing"]:
            return None
        reads["listing"] = listing
    else:
        return None
    if mutated is not None:
        reads["readme"] = mutated
    return reads


def main(argv):
    opts = {"net": "--net" in argv}
    if not os.path.isfile(README_PATH):
        print("no README.md beside this script at %s" % HERE)
        return 1
    reads = collect(opts)

    if "--print" in argv:
        for gen in ("3.0", "4.0", "5.0"):
            print("%-4s %s" % (gen, reads["lineage"][gen]))
        for e in PINNED:
            print("%-22s %s" % (e["id"], reads["pins"][e["id"]]))
        print("absence %s" % reads["absence"])
        law = reads["law"]
        print("laws commit %s | pdf %s bytes | layer %s bytes | layer sha %s | pages %s"
              % (law["commit"], law["pdf_bytes"], law["layer_bytes"], law["layer_sha"], law["pages"]))
        for l in law["laws"]:
            print("  law %s-%s %s" % (l["start"], l["end"], l["text"][:70]))
        if law["reason"]:
            print("  laws reason %s" % law["reason"])
        print("rootdoc %s" % reads["rootdoc"])
        print("wave rows %d from %s" % (len(reads["wave_csv"]), reads["wave_csv_path"]))
        print("licence headers %s" % reads["licences"])
        return 0

    total = 0
    skipped = []
    for name in CELLS:
        findings = CELL_FN[name](reads)
        if name == "NET" and reads["listing"] is None:
            skipped.append(name)
        print("%-10s %s" % (name, "ok" if not findings else "%d findings" % len(findings)))
        for f in findings:
            print("  - %s" % f)
        total += len(findings)

    uncovered = [c for c in CELLS if not any(m[1] == c for m in MUTANTS)]
    if uncovered:
        print("cells with no mutant: %s" % ", ".join(uncovered))
        total += len(uncovered)

    if "--selftest" in argv:
        print("--- selftest ---")
        caught = 0
        for name, cell, kind, payload in MUTANTS:
            mutated = apply_mutant(reads, kind, payload)
            if mutated is None:
                print("%-50s NOT APPLIED: the edit does not match its subject exactly once" % name)
                total += 1
                continue
            findings = CELL_FN[cell](mutated)
            if findings:
                print("%-50s caught by %s: %s" % (name, cell, findings[0][:88]))
                caught += 1
            else:
                print("%-50s NOT CAUGHT: %s graded green with this edit" % (name, cell))
                total += 1
        print("mutants %d | caught %d" % (len(MUTANTS), caught))

    verdict = "PASS" if total == 0 else "FAIL"
    print("findings %d | cells %d | skipped by name %s | %s"
          % (total, len(CELLS), ", ".join(skipped) if skipped else "none", verdict))
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))