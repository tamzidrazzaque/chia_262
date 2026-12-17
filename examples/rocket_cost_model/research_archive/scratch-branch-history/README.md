# Preserved scratch-branch history

This directory preserves five focused commits from the local research branch and
its tracked, uncommitted working-tree changes. It is an archival patch series,
not a patch to apply on top of the current canonical branch: that branch has
advanced independently and these same files now have different content.

To reconstruct the scratch branch in a disposable clone of this repository,
checkout the common base commit `5b023ff21179a8ea5e6bd639cc58653fddd513f3`,
apply the numbered messages in `commits/` with `git am` in lexical order, then
apply `uncommitted-tracked-changes.patch`. The archive manifest records exact
base, branch head and patch hashes. Review before using or merging; later
canonical commits may already contain, supersede or correct some material.

This records the research sequence without overwriting newer canonical files.
