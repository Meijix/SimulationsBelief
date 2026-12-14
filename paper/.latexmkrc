# Read by latexmk when it runs in this folder (from a terminal or from the
# editor's LaTeX extension, which calls latexmk on save).
#
# After every successful build of the paper, rebuild the colour-marked
# comparison SimulationsBelief_diff.pdf, so the two PDFs never drift apart.
# The script does nothing when it is itself the one building the paper.
# Delete this file, or comment the line out, to build only the paper.
$success_cmd = 'python3 make_diff.py --diff-only --quiet';
