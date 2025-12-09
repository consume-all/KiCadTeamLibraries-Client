"""
Edit advisory / conflict policy for KiCad parts.

This module does NOT implement hard/medium/soft "locks" as abstract
levels. Instead, it encodes your concrete semantics:

- A part is considered "locked for editing" if, and only if:
    * someone else is actively editing it, OR
    * the local part is known to be out of sync with the repo.

- If other users are only *viewing* the part we may show an optional
  soft warning, depending on settings.

- If other users are *editing* the part (or we are out of sync) we show
  a stronger warning, and may optionally auto-close the editor window,
  again depending on settings.

All of this is expressed as:

    EditContext + EditPolicySettings -> EditAdvisory

The logic lives here so the rest of the app (HUD, overlay, window
manager) can just consume `EditAdvisory` and act accordingly.
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List


class LocalEditState(Enum):
    """
    Local state: what is our KiCad instance doing with this part?
    """

    VIEWING = auto()
    EDITING = auto()


class RepoSyncState(Enum):
    """
    How does the local part relate to the repo version?

    IN_SYNC     -> Local matches repo (as far as we can tell).
    OUT_OF_SYNC -> Local differs from repo, or we know we'll have to merge.
    UNKNOWN     -> We haven't checked yet or cannot determine.
    """

    IN_SYNC = auto()
    OUT_OF_SYNC = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class EditContext:
    """
    Snapshot of everything we know about this edit session.

    Attributes
    ----------
    local_state : LocalEditState
        Whether we are viewing or editing the part locally.
    remote_viewers : List[str]
        Identifiers (e.g. usernames or "user@machine") of other sessions
        that are *viewing* this part.
    remote_editors : List[str]
        Identifiers of other sessions that are *editing* this part.
    repo_sync_state : RepoSyncState
        Relationship between local and repo version.
    """

    local_state: LocalEditState
    remote_viewers: List[str] = field(default_factory=list)
    remote_editors: List[str] = field(default_factory=list)
    repo_sync_state: RepoSyncState = RepoSyncState.UNKNOWN


@dataclass(frozen=True)
class EditPolicySettings:
    """
    Policy flags that control how aggressive we are with warnings
    and auto-closing when conflicts are detected.

    All of these are intended to be driven from user settings.
    """

    warn_on_remote_view: bool = True
    warn_on_remote_edit: bool = True
    auto_close_on_remote_edit: bool = False

    warn_on_repo_out_of_sync: bool = True
    auto_close_on_repo_out_of_sync: bool = False


@dataclass(frozen=True)
class EditAdvisory:
    """
    Result of applying policy to an EditContext.

    Attributes
    ----------
    is_locked_for_editing : bool
        True if, according to your definition, the part should be
        considered "locked" (someone else editing OR out-of-sync).
    show_soft_warning : bool
        True if we should show a soft, informational warning
        (e.g., others viewing).
    show_hard_warning : bool
        True if we should show a stronger warning about likely
        conflicts / unsafe editing.
    should_auto_close : bool
        True if policy says the editor window should be auto-closed
        (only ever true while we are EDITING).
    reason : str
        Human-readable explanation primarily for logging / debugging.
    """

    is_locked_for_editing: bool
    show_soft_warning: bool
    show_hard_warning: bool
    should_auto_close: bool
    reason: str


def compute_edit_advisory(
    ctx: EditContext, settings: EditPolicySettings
) -> EditAdvisory:
    """
    Compute an edit advisory from the given context and policy.

    This function encodes your rules:

    - "Locked for editing" means:
        * We are editing AND someone else is editing, OR
        * The repo is OUT_OF_SYNC (regardless of local_state).

    - Soft warning:
        * Any remote viewers, and `warn_on_remote_view` is True.

    - Hard warning:
        * Any remote editors, and `warn_on_remote_edit` is True, OR
        * Repo is OUT_OF_SYNC and `warn_on_repo_out_of_sync` is True.

    - Auto-close:
        * Only if we are EDITING, and either:
            - remote editors present AND `auto_close_on_remote_edit` True, OR
            - repo OUT_OF_SYNC AND `auto_close_on_repo_out_of_sync` True.
    """
    if not isinstance(ctx.local_state, LocalEditState):
        raise TypeError(
            "ctx.local_state must be a LocalEditState, "
            f"got {type(ctx.local_state)!r}"
        )

    if not isinstance(ctx.repo_sync_state, RepoSyncState):
        raise TypeError(
            "ctx.repo_sync_state must be a RepoSyncState, "
            f"got {type(ctx.repo_sync_state)!r}"
        )

    remote_viewers = ctx.remote_viewers or []
    remote_editors = ctx.remote_editors or []

    others_viewing = len(remote_viewers) > 0
    others_editing = len(remote_editors) > 0
    out_of_sync = ctx.repo_sync_state is RepoSyncState.OUT_OF_SYNC

    # 1) Determine "locked for editing" according to your definition.
    is_locked = False
    reasons = []

    if ctx.local_state is LocalEditState.EDITING and others_editing:
        is_locked = True
        reasons.append("other editors present")

    if out_of_sync:
        is_locked = True
        reasons.append("local part is out of sync with repo")

    # 2) Decide warnings.
    show_soft = False
    show_hard = False

    if others_viewing and settings.warn_on_remote_view:
        show_soft = True
        reasons.append("others are viewing this part")

    if others_editing and settings.warn_on_remote_edit:
        show_hard = True
        # don't duplicate reason; "other editors present" already added above
        if "other editors present" not in reasons:
            reasons.append("other editors present")

    if out_of_sync and settings.warn_on_repo_out_of_sync:
        show_hard = True
        if "local part is out of sync with repo" not in reasons:
            reasons.append("local part is out of sync with repo")

    # 3) Auto-close decision (only when we are editing locally).
    should_auto_close = False

    if ctx.local_state is LocalEditState.EDITING:
        if others_editing and settings.auto_close_on_remote_edit:
            should_auto_close = True
            reasons.append("auto-close due to remote edit")
        elif out_of_sync and settings.auto_close_on_repo_out_of_sync:
            should_auto_close = True
            reasons.append("auto-close due to repo out-of-sync")

    # Build a single reason string.
    if reasons:
        reason_text = "; ".join(dict.fromkeys(reasons))  # dedupe + keep order
    else:
        reason_text = "no conflicts detected"

    return EditAdvisory(
        is_locked_for_editing=is_locked,
        show_soft_warning=show_soft,
        show_hard_warning=show_hard,
        should_auto_close=should_auto_close,
        reason=reason_text,
    )
