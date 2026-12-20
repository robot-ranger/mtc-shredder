"""Pins down the hand-patched pymtconnect install that mtc_shredder depends
on (see docs/pymtconnect-path.md). These edits live only in the installed
.venv package, not upstream, and are silently lost on a plain reinstall
(`uv sync` from a clean cache, a fresh venv, bumping pymtconnect, etc.).

If this module's tests fail, it almost certainly means the patch is gone
and `mtc_shredder.main()` will crash immediately (TypeError: probe() /
current() / stream_sample() got an unexpected keyword argument 'path_map',
or AttributeError: 'Event'/'Condition' object has no attribute 'path')
rather than some regression in mtc_shredder itself.
"""

from __future__ import annotations

import inspect

from pymtconnect import mtconnect_client
from pymtconnect.Classes.ObservationInformationModel.Condition import Condition
from pymtconnect.Classes.ObservationInformationModel.Event import Event


def test_probe_accepts_path_map_kwarg_in_current_and_stream_sample():
    assert "path_map" in inspect.signature(mtconnect_client.current).parameters
    assert "path_map" in inspect.signature(mtconnect_client.stream_sample).parameters


def test_build_path_map_function_exists():
    assert hasattr(mtconnect_client, "build_path_map")
    assert callable(mtconnect_client.build_path_map)


def test_event_and_condition_expose_path_property():
    evt = Event.from_dict(
        {
            "value": "AUTOMATIC",
            "dataItemId": "mode1",
            "name": "mode",
            "sequence": 1,
            "timestamp": "2026-08-28T00:00:00Z",
            "type": "CONTROLLER_MODE",
        }
    )
    assert hasattr(evt, "path")

    cond = Condition.from_dict(
        {
            "value": "",
            "dataItemId": "sys1",
            "name": "sys",
            "sequence": 1,
            "timestamp": "2026-08-28T00:00:00Z",
            "type": "SYSTEM",
        }
    )
    assert hasattr(cond, "path")


def test_path_falls_back_to_shallow_form_without_path_map():
    """docs/pymtconnect-path.md: .path still works without a path_map — a
    shallow device/immediate-component/dataItem path built from the fields
    _parse_current always injects from the streamed ComponentStream."""
    evt = Event.from_dict(
        {
            "value": "AUTOMATIC",
            "dataItemId": "mode1",
            "name": "mode",
            "sequence": 1,
            "timestamp": "2026-08-28T00:00:00Z",
            "type": "CONTROLLER_MODE",
        }
    )
    evt.device_name = "OKUMA"
    evt.component = "Controller"

    assert isinstance(evt.path, str)
    assert evt.path
