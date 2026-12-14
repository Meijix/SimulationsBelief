#!/usr/bin/env python3
"""Build the paper in its two versions.

    python3 paper/make_diff.py

writes, next to this file,

    SimulationsBelief.pdf        the paper as it is now
    SimulationsBelief_diff.pdf   the same text, with everything that changed
                                 since the base version marked in colour

In the comparison, blue text is new, red struck-out text was removed, and
black text is unchanged. A new figure has a blue frame. A removed figure
becomes a red note with its old caption.

The base version is the last commit of a co-author on SimulationsBelief.tex,
that is, the last commit whose author is not the git user of this machine.
It is chosen this way, and not as HEAD, so that committing our own work does
not empty the comparison. Use --base to compare with any other commit.

The source is never modified: latexdiff works on copies inside .diff_build/.

Options:
    --base REV    compare with this commit instead of the co-author's last one
    --diff-only   build only the comparison (this is what .latexmkrc calls
                  after each successful build of the paper)
    --quiet       print nothing unless something fails

Needs latexdiff and latexmk (both come with TeX Live / MacTeX) and git. Only
the standard library of Python is used.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys

PAPER = os.path.dirname(os.path.abspath(__file__))
NAME = "SimulationsBelief"
WORK = os.path.join(PAPER, ".diff_build")

# Colours of the marks. Plain blue, with no underline, keeps long new
# sections readable; removed text keeps latexdiff's red strike-out.
NEW_COLOUR = "1257D0"

# The hook in .latexmkrc runs this script after every build of the paper. The
# full run below builds the paper itself, which would fire the hook and build
# the comparison twice; this variable tells the nested call to do nothing.
SKIP_VAR = "PAPER_DIFF_SKIP"

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def run(cmd, cwd, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def git(*args):
    r = run(["git", *args], PAPER)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed:\n{r.stderr.strip()}")
    return r.stdout


def default_base():
    """Last commit on the .tex whose author is not the local git user."""
    me = (git("config", "user.name").strip(), git("config", "user.email").strip())
    log = git("log", "--format=%H|%an|%ae", "--", f"{NAME}.tex").splitlines()
    for line in log:
        commit, name, email = line.split("|")
        if name != me[0] and email != me[1]:
            return commit
    # Every commit is ours (or there is no co-author yet): fall back to HEAD.
    return "HEAD"


def braced(text, start):
    """Text of the brace group that opens at text[start] == '{'."""
    depth, i = 0, start
    while True:
        depth += text[i] == "{"
        depth -= text[i] == "}"
        if depth == 0:
            return text[start + 1:i]
        i += 1


def hide_removed_figures(old, new):
    """Replace each figure of the base that the paper no longer uses by a word.

    latexdiff compares word by word. Given an old figure block and the new
    paragraphs that took its place, it pairs them up, and the result mixes a
    struck-out caption with unrelated new text and can leave a table broken.
    A removed figure is therefore turned into a single placeholder word
    before the comparison, and into a red note with its caption after it.
    """
    used = set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", new))
    removed = []

    def swap(match):
        block = match.group(0)
        image = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", block)
        if image is None or image.group(1) in used or len(removed) >= len(LETTERS):
            return block
        at = block.find(r"\caption{")
        caption = braced(block, at + len(r"\caption")) if at >= 0 else ""
        removed.append((image.group(1), caption))
        return "\n\nDIFOLDFIG%s\n\n" % LETTERS[len(removed) - 1]

    old = re.sub(r"[ \t]*\\begin\{figure\}.*?\\end\{figure\}", swap, old, flags=re.S)
    return old, removed


def restore_removed_figures(diff, removed):
    for k, (image, caption) in enumerate(removed):
        token = "DIFOLDFIG" + LETTERS[k]
        note = (r"{\color{red}\small\textit{[Removed figure ``%s'', with this caption:]} %s\par}"
                % (image, caption))
        alone = re.compile(r"\\DIFdel\{\s*%s\s*\}" % token)
        if alone.search(diff):
            diff = alone.sub(lambda m: note, diff, count=1)
        else:
            # The word was merged into a longer removed passage. A caption
            # cannot go inside a strike-out, so only the name is kept.
            diff = diff.replace(token, "[removed figure: %s]" % image)
    return diff


def mark_up(diff, base_commit):
    """Adjust what latexdiff wrote: colours, the listing, and a legend."""
    diff = diff.replace(
        r"\providecommand{\DIFaddtex}[1]{{\protect\color{blue}\uwave{#1}}}",
        r"\definecolor{DIFnew}{HTML}{%s}\providecommand{\DIFaddtex}[1]{{\protect\color{DIFnew}#1}}" % NEW_COLOUR)
    diff = diff.replace(r"moredelim=[il][\color{blue}\uwave]{\%DIF\ >\ }",
                        r"moredelim=[il][\color{DIFnew}]{\%DIF\ >\ }")

    # Inside a listing, latexdiff marks each new line with "%DIF > ". On an
    # empty line the mark has nothing to colour and would be printed as is.
    def clean_listing(match):
        return re.sub(r"(?m)^%DIF > *$", "", match.group(0))

    diff = re.sub(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", clean_listing, diff, flags=re.S)

    short, date = git("log", "-1", "--format=%h|%ad", "--date=format:%-d %B %Y", base_commit).strip().split("|")
    legend = (
        "\\maketitle\n\n\\noindent\\fbox{\\parbox{\\dimexpr\\textwidth-2\\fboxsep-2\\fboxrule}{\\small "
        "Comparison with the version of %s (commit \\texttt{%s}). "
        "{\\color{DIFnew}Blue text is new.} {\\color{red}\\sout{Red struck-out text was removed.}} "
        "Black text is unchanged. A figure in a blue frame is new. "
        "{\\color{red}A red note marks each removed figure and gives its caption.}}}\n\\bigskip\n"
        % (date, short))
    return diff.replace("\\maketitle", legend, 1)


def build_diff(base, say):
    for tool in ("latexdiff", "latexmk"):
        if shutil.which(tool) is None:
            raise SystemExit(f"{tool} not found on PATH (it comes with TeX Live / MacTeX).")
    base_commit = git("rev-parse", base).strip()
    prefix = git("rev-parse", "--show-prefix").strip()  # "paper/"
    old = git("show", f"{base_commit}:{prefix}{NAME}.tex")
    with open(os.path.join(PAPER, f"{NAME}.tex"), encoding="utf8") as f:
        new = f.read()

    old, removed = hide_removed_figures(old, new)
    os.makedirs(WORK, exist_ok=True)
    for name, text in (("old.tex", old), ("new.tex", new)):
        with open(os.path.join(WORK, name), "w", encoding="utf8") as f:
            f.write(text)

    # --math-markup=whole: a changed formula is shown old and new, complete,
    # instead of marked symbol by symbol, which often does not compile.
    # PICTUREENV: tikz pictures are taken as a block, never marked inside.
    r = run(["latexdiff", "--encoding=utf8", "--math-markup=whole", "--graphics-markup=new-only",
             "--config", r"PICTUREENV=(?:picture|tikzpicture|DIFnomarkup)[\w\d*@]*",
             "old.tex", "new.tex"], WORK)
    if r.returncode != 0:
        raise SystemExit("latexdiff failed:\n" + r.stderr.strip())
    diff = mark_up(restore_removed_figures(r.stdout, removed), base_commit)
    with open(os.path.join(WORK, f"{NAME}_diff.tex"), "w", encoding="utf8") as f:
        f.write(diff)

    # The comparison is compiled in .diff_build/, so its auxiliary files do
    # not mix with those of the paper. TEXINPUTS and BIBINPUTS let it find
    # the figures and the bibliography in this folder. latexmk reads the
    # .latexmkrc of the folder it runs in, and .diff_build/ has none, so the
    # hook does not fire again from here.
    env = dict(os.environ, **{SKIP_VAR: "1"})
    for var in ("TEXINPUTS", "BIBINPUTS", "BSTINPUTS"):
        env[var] = PAPER + ("//" if var == "TEXINPUTS" else "") + os.pathsep + os.environ.get(var, "")
    r = run(["latexmk", "-pdf", "-interaction=nonstopmode", f"{NAME}_diff.tex"], WORK, env)
    built = os.path.join(WORK, f"{NAME}_diff.pdf")
    if r.returncode != 0 or not os.path.exists(built):
        raise SystemExit(f"The comparison did not compile; see {os.path.join(WORK, NAME + '_diff.log')}")
    shutil.copyfile(built, os.path.join(PAPER, f"{NAME}_diff.pdf"))
    say(f"{NAME}_diff.pdf  (changes since {base_commit[:7]})")


def build_paper(say):
    env = dict(os.environ, **{SKIP_VAR: "1"})
    r = run(["latexmk", "-pdf", "-interaction=nonstopmode", f"{NAME}.tex"], PAPER, env)
    if r.returncode != 0:
        raise SystemExit(f"The paper did not compile; see {os.path.join(PAPER, NAME + '.log')}")
    say(f"{NAME}.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", help="commit to compare with (default: the co-author's last commit on the .tex)")
    parser.add_argument("--diff-only", action="store_true", help="build only the comparison")
    parser.add_argument("--quiet", action="store_true", help="print nothing unless something fails")
    args = parser.parse_args()

    if args.diff_only and os.environ.get(SKIP_VAR):
        return  # nested call from the hook during a full run; see SKIP_VAR
    say = (lambda *_: None) if args.quiet else (lambda text: print("built", text))
    if not args.diff_only:
        build_paper(say)
    build_diff(args.base or default_base(), say)


if __name__ == "__main__":
    main()
