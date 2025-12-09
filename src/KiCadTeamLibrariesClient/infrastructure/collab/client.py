from __future__ import annotations

from typing import Optional, Dict, Any, List

from ...config.models import Settings
from ...domain.collab_models import (
    UserIdentity,
    PartCollabSnapshot,
    LockState,
    EditSession
)

def get_part_collab_snapshot(
        settings: Settings,
        kicad_lib_id: str,
        editor_type: str,
        is_dirty: bool,
        me: UserIdentity
    ) -> PartCollabSnapshot:

    if (
        not settings.features.collab_enabled
        or not settings.cloud.enabled
        or not settings.cloud.base_url.strip()
    ):
        return PartCollabSnapshot(
            kicad_lib_id=kicad_lib_id,
            lock_state=LockState.UNKNOWN,
            sessions=[]
        )

    try:
        # TODO: implement real HTTP call + JSON mapping here.
        # Pretend structure from the server
        data: Dict[str, Any] = {
            "lock" : {
                "state": "free",
                "holderUser": None,
                "holderMachine": None
            },
            "sessions": [
                {
                    "kicadLibId": kicad_lib_id,
                    "editorType": editor_type,
                    "userName": me.user_name,
                    "machineAlias": me.machine_alias,
                    "isDirty": is_dirty,
                    "windowTitleRaw": None
                    # startedAt/lastHeartbeat omitted for now
                }
            ]
        }

        # --- Map Sessions ---
        sessions_json: List[Dict[str, Any]] = data.get("sessions", [])
        sessions: List[EditSession] = []

        for s in sessions_json:
            sessions.append(
                EditSession(
                    kicad_lib_id = s.get("kicadLibId", kicad_lib_id),
                    editor_type = s.get("editorType", editor_type),
                    user = UserIdentity(
                        user_name = s.get("userName", ""),
                        machine_alias = s.get("machineAlias", "")
                    ),
                    is_dirty = bool(s.get("isDirty", False))
                )
            )

        # --- Map Lock ---
        lock_json: Dict[str, Any] = data.get("lock", {})
        server_state = str(lock_json.get("state", "unknown"))
        holder_user = lock_json.get("holderUser")
        holder_machine = lock_json.get("holderMachine")

        holder_identity: Optional[UserIdentity]
        if holder_user is not None and holder_machine is not None:
            holder_identity = UserIdentity(
                user_name = str(holder_user),
                machine_alias = str(holder_machine)
            )
        else:
            holder_identity = None

        lock_state = _map_server_lock_to_client(
            server_state = server_state,
            holder = holder_identity,
            me = me
        )

        return PartCollabSnapshot(
            kicad_lib_id=kicad_lib_id,
            lock_state=lock_state,
            sessions=sessions,
        )
    except Exception:
        return PartCollabSnapshot(
            kicad_lib_id=kicad_lib_id,
            lock_state=LockState.UNKNOWN,
            sessions=[]
        )

def _map_server_lock_to_client(
        server_state: str,
        holder: Optional[UserIdentity],
        me: UserIdentity
) -> LockState:
    
    server_state = (server_state or "").lower().strip()
    if server_state == "free":
        return LockState.FREE
    if server_state == "held":
        if holder is not None:
            if (
                holder.user_name == me.user_name
                and holder.machine_alias == me.machine_alias
            ):
                return LockState.HELD_BY_ME
            return LockState.HELD_BY_OTHER
        return LockState.UNKNOWN
    return LockState.UNKNOWN
