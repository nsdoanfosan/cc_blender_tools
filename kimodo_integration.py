# Copyright (C) 2026 PARK
#
# This file is part of a modified CC/iC Blender Tools distribution and is
# licensed under the GNU General Public License version 3 or later.

"""Small public bridge used by Kimodo Blender Bridge.

The stock Data Link already transports actors and animation sequences.  This
module adds only the orchestration state needed to request the single avatar
currently selected in iClone and identify it after the normal actor import.
"""

from __future__ import annotations

import bpy

from . import utils


REQUEST_TYPE = "KIMODO_TARGET"
REQUIRED_CC_BONES = {
    "RL_BoneRoot",
    "CC_Base_Hip",
    "CC_Base_L_Upperarm",
    "CC_Base_R_Upperarm",
}

_request_pending = False
_target_link_id = ""
_target_name = ""
_request_error = ""


def reset_request():
    global _request_pending, _target_link_id, _target_name, _request_error
    _request_pending = False
    _target_link_id = ""
    _target_name = ""
    _request_error = ""


def start_link():
    """Start the stock Blender Data Link client if it is not running."""
    from . import link

    service = link.get_link_service()
    if not service or not (service.is_connected or service.is_connecting):
        bpy.ops.ccic.datalink(param="START")


def is_connected():
    from . import link

    service = link.get_link_service()
    return bool(service and service.is_connected)


def request_selected_avatar():
    """Ask the paired iClone plug-in to send its one selected avatar."""
    global _request_pending, _target_link_id, _target_name, _request_error
    from . import link

    service = link.get_link_service()
    if not service or not service.is_connected:
        raise RuntimeError("Reallusion Data Link is not connected")

    _request_pending = True
    _target_link_id = ""
    _target_name = ""
    _request_error = ""
    service.send(
        link.OpCodes.REQUEST,
        link.encode_from_json({"type": REQUEST_TYPE, "actors": []}),
    )


def receive_confirm(data):
    """Consume a Kimodo target reply; return False for normal confirmations."""
    global _request_pending, _target_link_id, _target_name, _request_error
    from . import link

    payload = link.decode_to_json(data)
    if payload.get("type") != REQUEST_TYPE:
        return False

    actors = payload.get("actors") or []
    _request_error = str(payload.get("error") or "")
    if len(actors) == 1:
        _target_link_id = str(actors[0].get("link_id") or "")
        _target_name = str(actors[0].get("name") or "")
    else:
        _target_link_id = ""
        _target_name = ""
    _request_pending = not bool(_request_error)
    return True


def _is_cc_armature(obj):
    return bool(
        obj
        and obj.type == "ARMATURE"
        and REQUIRED_CC_BONES <= set(obj.data.bones.keys())
    )


def find_requested_target():
    """Return the imported CC armature once the stock actor import completes."""
    global _request_pending
    if not _target_link_id:
        return None
    for obj in bpy.context.scene.objects:
        if _is_cc_armature(obj) and utils.get_rl_link_id(obj) == _target_link_id:
            _request_pending = False
            return obj
    return None


def request_state():
    return {
        "pending": _request_pending,
        "target_link_id": _target_link_id,
        "target_name": _target_name,
        "error": _request_error,
    }
