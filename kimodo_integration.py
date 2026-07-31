# Copyright (C) 2026 PARK
#
# This file is part of a modified CC/iC Blender Tools distribution and is
# licensed under the GNU General Public License version 3 or later.

"""Public Data Link orchestration used by Kimodo Blender Bridge."""

from __future__ import annotations

import bpy

from . import utils


CATALOG_REQUEST_TYPE = "KIMODO_CATALOG"
TARGET_REQUEST_TYPE = "KIMODO_TARGET"
REQUIRED_CC_BONES = {
    "RL_BoneRoot",
    "CC_Base_Hip",
    "CC_Base_L_Upperarm",
    "CC_Base_R_Upperarm",
}

_catalog_pending = False
_catalog_received = False
_catalog = {}
_catalog_error = ""

_request_pending = False
_target_confirmed = False
_target_link_id = ""
_target_name = ""
_request_error = ""
_request_error_code = ""


def reset_request():
    global _catalog_pending, _catalog_received, _catalog, _catalog_error
    global _request_pending, _target_confirmed, _target_link_id, _target_name
    global _request_error, _request_error_code
    _catalog_pending = False
    _catalog_received = False
    _catalog = {}
    _catalog_error = ""
    _request_pending = False
    _target_confirmed = False
    _target_link_id = ""
    _target_name = ""
    _request_error = ""
    _request_error_code = ""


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


def _connected_service():
    from . import link

    service = link.get_link_service()
    if not service or not service.is_connected:
        raise RuntimeError("Reallusion Data Link is not connected")
    return link, service


def request_avatar_catalog():
    """Ask iClone for the current project identity and every avatar."""
    global _catalog_pending, _catalog_received, _catalog, _catalog_error
    link, service = _connected_service()
    _catalog_pending = True
    _catalog_received = False
    _catalog = {}
    _catalog_error = ""
    service.send(
        link.OpCodes.REQUEST,
        link.encode_from_json({"type": CATALOG_REQUEST_TYPE, "actors": []}),
    )


def request_avatar_target(project_key, link_id):
    """Ask iClone to send the exact avatar registered for this project."""
    global _request_pending, _target_confirmed, _target_link_id, _target_name
    global _request_error, _request_error_code
    link, service = _connected_service()
    _request_pending = True
    _target_confirmed = False
    _target_link_id = str(link_id or "")
    _target_name = ""
    _request_error = ""
    _request_error_code = ""
    service.send(
        link.OpCodes.REQUEST,
        link.encode_from_json({
            "type": TARGET_REQUEST_TYPE,
            "project_key": str(project_key or ""),
            "link_id": _target_link_id,
            "actors": [],
        }),
    )


def receive_confirm(data):
    """Consume Kimodo catalog/target replies; return False for stock replies."""
    global _catalog_pending, _catalog_received, _catalog, _catalog_error
    global _request_pending, _target_confirmed, _target_link_id, _target_name
    global _request_error, _request_error_code
    from . import link

    payload = link.decode_to_json(data)
    request_type = payload.get("type")
    if request_type == CATALOG_REQUEST_TYPE:
        _catalog = {
            "project": dict(payload.get("project") or {}),
            "actors": list(payload.get("actors") or []),
            "project_needs_save": bool(payload.get("project_needs_save")),
        }
        _catalog_error = str(payload.get("error") or "")
        _catalog_pending = False
        _catalog_received = True
        return True
    if request_type != TARGET_REQUEST_TYPE:
        return False

    actors = payload.get("actors") or []
    _request_error = str(payload.get("error") or "")
    _request_error_code = str(payload.get("error_code") or "")
    if len(actors) == 1:
        _target_link_id = str(actors[0].get("link_id") or "")
        _target_name = str(actors[0].get("name") or "")
        _target_confirmed = True
    else:
        _target_link_id = ""
        _target_name = ""
        _target_confirmed = False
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
    if not _target_confirmed or not _target_link_id:
        return None
    for obj in bpy.context.scene.objects:
        if _is_cc_armature(obj) and utils.get_rl_link_id(obj) == _target_link_id:
            _request_pending = False
            return obj
    return None


def catalog_state():
    return {
        "pending": _catalog_pending,
        "received": _catalog_received,
        "catalog": _catalog,
        "error": _catalog_error,
    }


def request_state():
    return {
        "pending": _request_pending,
        "confirmed": _target_confirmed,
        "target_link_id": _target_link_id,
        "target_name": _target_name,
        "error": _request_error,
        "error_code": _request_error_code,
    }
