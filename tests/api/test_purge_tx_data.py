from scripts.setup.purge_tx_data import plan_tx_fields, station_tx_fields


def test_station_fields_cover_heartbeat_and_desired_state_but_nothing_else() -> None:
    station = {
        "name": "Bridge",
        "capture_state": "listening",
        "tx_state": "idle",
        "ptt_ready": False,
        "ptt_error": None,
        "desired_state": {"running": True, "tx_audio_device_id": "usb-out"},
    }
    assert station_tx_fields(station) == [
        "tx_state",
        "ptt_ready",
        "ptt_error",
        "desired_state.tx_audio_device_id",
    ]


def test_clean_documents_need_no_update() -> None:
    assert station_tx_fields({"name": "Bridge", "desired_state": {"running": False}}) == []
    assert station_tx_fields({}) == []
    assert plan_tx_fields({"id": "free", "history_past_days": 0}) == []
    assert plan_tx_fields({"id": "free", "tx_max_recording_seconds": 60}) == [
        "tx_max_recording_seconds"
    ]
