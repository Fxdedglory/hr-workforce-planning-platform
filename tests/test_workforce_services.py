from __future__ import annotations

import json
from pathlib import Path

from app.backend.services import (
    ContinuousOptions,
    GeneratorGateway,
    OperationContext,
    OperationResult,
    ReadinessService,
    ReadinessSnapshot,
    WorkforceService,
)


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_service_models_instantiate() -> None:
    context = OperationContext(trigger="human_admin", request_id="req-1", actor_label="local reviewer")
    result = OperationResult(status="accepted", action="validate", payload={"row_count": 10})
    options = ContinuousOptions(cycles=2, interval_seconds=5)
    snapshot = ReadinessSnapshot(
        api_connected=True,
        storage_backend="csv",
        generation_status="completed",
        validation_status="passed",
        export_status="current",
    )

    assert context.trigger == "human_admin"
    assert context.source == "api"
    assert result.payload["row_count"] == 10
    assert options.cycles == 2
    assert snapshot.storage_backend == "csv"


def test_workforce_service_returns_readiness_snapshot(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    export_root = tmp_path / "exports"
    _write_json(
        data_root / "metadata" / "generation_status.json",
        {
            "status": "completed",
            "generated_at": "2026-06-01T10:00:00Z",
            "generation_run_id": "gen-1",
        },
    )
    _write_json(
        data_root / "metadata" / "validation_latest.json",
        {
            "validation_status": "passed",
            "validated_at": "2026-06-01T10:05:00Z",
            "validation_run_id": "val-1",
            "error_count": 0,
            "warning_count": 0,
            "issue_count": 0,
        },
    )
    _write_json(
        export_root / "latest_manifest.json",
        {
            "extraction_batch_id": "export-1",
            "generated_at": "2026-06-01T10:10:00Z",
            "file_count": 2,
            "row_count": 20,
            "batch_path": str(export_root / "export-1"),
        },
    )

    snapshot = WorkforceService(
        generator_gateway=GeneratorGateway(),
        data_root=data_root,
        export_root=export_root,
    ).get_readiness()

    assert snapshot.service_status == "ok"
    assert snapshot.generation_status == "completed"
    assert snapshot.latest_generation_at == "2026-06-01T10:00:00Z"
    assert snapshot.validation_status == "passed"
    assert snapshot.validation_freshness == "current"
    assert snapshot.export_status == "current"
    assert snapshot.latest_export_batch == "export-1"
    assert snapshot.latest_export_file_count == 2
    assert snapshot.latest_export_row_count == 20
    assert snapshot.warning_count == 0


def test_readiness_service_marks_stale_validation_and_export(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    export_root = tmp_path / "exports"
    _write_json(
        data_root / "metadata" / "generation_status.json",
        {
            "status": "completed",
            "generated_at": "2026-06-02T10:00:00Z",
            "generation_run_id": "gen-2",
        },
    )
    _write_json(
        data_root / "metadata" / "validation_latest.json",
        {
            "validation_status": "passed",
            "validated_at": "2026-06-01T10:05:00Z",
            "validation_run_id": "val-1",
            "error_count": 0,
            "warning_count": 0,
            "issue_count": 0,
        },
    )
    _write_json(
        export_root / "latest_manifest.json",
        {
            "extraction_batch_id": "export-1",
            "generated_at": "2026-06-01T10:10:00Z",
            "file_count": 2,
            "row_count": 20,
        },
    )

    snapshot = ReadinessService(data_root=data_root, export_root=export_root).get_readiness()

    assert snapshot.service_status == "warning"
    assert snapshot.validation_freshness == "stale"
    assert snapshot.export_freshness == "stale"
    assert snapshot.export_status == "stale"
    assert "Validation is older than latest generation." in snapshot.warnings
    assert "Export is older than latest generation." in snapshot.warnings


def test_readiness_service_handles_missing_metadata(tmp_path: Path) -> None:
    snapshot = ReadinessService(data_root=tmp_path / "missing-data").get_readiness()

    assert snapshot.service_status == "warning"
    assert snapshot.generation_status == "missing"
    assert snapshot.validation_status == "missing"
    assert snapshot.export_status == "missing"
    assert snapshot.validation_freshness == "unknown"
    assert snapshot.export_freshness == "unknown"
    assert "Generation metadata is missing." in snapshot.warnings
    assert "Validation metadata is missing." in snapshot.warnings
    assert "Export manifest is missing." in snapshot.warnings


def test_generator_gateway_calls_injected_script_functions(tmp_path: Path) -> None:
    calls: list[tuple[str, dict[str, object]]] = []

    def recorder(name: str):
        def _record(**kwargs: object) -> dict[str, object]:
            calls.append((name, kwargs))
            return {"called": name}

        return _record

    gateway = GeneratorGateway(
        generate_all_fn=recorder("generate_all"),
        run_incremental_fn=recorder("run_incremental"),
        validate_all_fn=recorder("validate_all"),
        create_export_batch_fn=recorder("create_export_batch"),
        request_continuous_stop_fn=recorder("request_continuous_stop"),
    )
    export_root = tmp_path / "exports"

    assert gateway.generate_all(
        seed=7,
        root=tmp_path,
        scale=2,
        profile="small",
        start_date="2026-01-01",
        end_date="2026-01-31",
    ) == {"called": "generate_all"}
    assert gateway.run_incremental(seed=8, root=tmp_path, scale=3, cycle=4) == {"called": "run_incremental"}
    assert gateway.validate_all(root=tmp_path, start_date="2026-01-01", end_date="2026-01-31") == {"called": "validate_all"}
    assert gateway.create_export_batch(root=tmp_path, export_root_override=export_root, batch_id="batch-1") == {
        "called": "create_export_batch"
    }
    assert gateway.request_continuous_stop(root=tmp_path) == {"called": "request_continuous_stop"}

    assert calls == [
        (
            "generate_all",
            {
                "seed": 7,
                "root": tmp_path,
                "scale": 2,
                "profile": "small",
                "start_date": "2026-01-01",
                "end_date": "2026-01-31",
            },
        ),
        ("run_incremental", {"seed": 8, "root": tmp_path, "scale": 3, "cycle": 4}),
        ("validate_all", {"root": tmp_path, "start_date": "2026-01-01", "end_date": "2026-01-31"}),
        ("create_export_batch", {"root": tmp_path, "export_root_override": export_root, "batch_id": "batch-1"}),
        ("request_continuous_stop", {"root": tmp_path}),
    ]


def test_generator_gateway_start_continuous_process_uses_injected_popen(tmp_path: Path) -> None:
    popen_calls: list[tuple[list[str], dict[str, object]]] = []

    class FakeProcess:
        pid = 12345

    def fake_popen(args: list[str], **kwargs: object) -> FakeProcess:
        popen_calls.append((args, kwargs))
        return FakeProcess()

    cwd = tmp_path / "repo"
    output_root = tmp_path / "data"
    export_root = tmp_path / "exports"
    gateway = GeneratorGateway(popen_fn=fake_popen, executable="python-test", cwd=cwd)

    result = gateway.start_continuous_process(
        interval_seconds=10,
        cycles=3,
        seed=99,
        scale=1,
        infinite=True,
        root=output_root,
        export_root=export_root,
    )

    assert result == {
        "status": "started",
        "pid": 12345,
        "interval_seconds": 10,
        "cycles": "infinite",
        "seed": 99,
        "scale": 1,
    }
    assert len(popen_calls) == 1
    args, kwargs = popen_calls[0]
    assert args == [
        "python-test",
        "-m",
        "scripts.run_continuous_generation",
        "--interval-seconds",
        "10",
        "--cycles",
        "3",
        "--seed",
        "99",
        "--scale",
        "1",
        "--output-root",
        str(output_root),
        "--export-root",
        str(export_root),
        "--infinite",
    ]
    assert kwargs["cwd"] == cwd
    assert "creationflags" in kwargs


def test_workforce_service_calls_gateway_methods_with_expected_parameters(tmp_path: Path) -> None:
    class FakeGateway:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        def generate_all(self, **kwargs: object) -> dict[str, object]:
            self.calls.append(("generate_all", kwargs))
            return {"status": {"status": "completed"}, "row_counts": {"adp_workers": 10}}

        def run_incremental(self, **kwargs: object) -> dict[str, object]:
            self.calls.append(("run_incremental", kwargs))
            return {"status": "completed", "action_count": 3}

        def validate_all(self, **kwargs: object) -> dict[str, object]:
            self.calls.append(("validate_all", kwargs))
            return {"validation_status": "passed", "error_count": 0}

        def create_export_batch(self, **kwargs: object) -> dict[str, object]:
            self.calls.append(("create_export_batch", kwargs))
            return {"extraction_batch_id": "batch-1", "file_count": 51}

        def start_continuous_process(self, **kwargs: object) -> dict[str, object]:
            self.calls.append(("start_continuous_process", kwargs))
            return {"status": "started", "pid": 123}

        def request_continuous_stop(self, **kwargs: object) -> dict[str, object]:
            self.calls.append(("request_continuous_stop", kwargs))
            return {"status": "stop_requested"}

    gateway = FakeGateway()
    data_root = tmp_path / "data"
    export_root = tmp_path / "exports"
    service = WorkforceService(
        generator_gateway=gateway,
        data_root=data_root,
        export_root=export_root,
        default_seed=101,
    )
    context = OperationContext(trigger="human_admin", source="ui")

    seed_result = service.generate_seed(context)
    incremental_result = service.run_incremental(context, scale=2, cycle=7)
    validation_result = service.validate_current_data(context)
    export_result = service.create_export_batch(context, batch_id="batch-1")
    continuous_result = service.start_continuous(
        context,
        ContinuousOptions(interval_seconds=9, cycles=4, seed=202, scale=1),
    )
    stop_result = service.stop_continuous(context)

    assert seed_result.action == "seed_generation"
    assert seed_result.status == "completed"
    assert seed_result.payload["row_counts"] == {"adp_workers": 10}
    assert incremental_result.action == "incremental_generation"
    assert incremental_result.payload["action_count"] == 3
    assert validation_result.status == "passed"
    assert export_result.payload["extraction_batch_id"] == "batch-1"
    assert continuous_result.payload["pid"] == 123
    assert stop_result.status == "stop_requested"
    assert gateway.calls == [
        ("generate_all", {"seed": 101, "root": data_root}),
        ("run_incremental", {"seed": 101, "root": data_root, "scale": 2, "cycle": 7}),
        ("validate_all", {"root": data_root}),
        ("create_export_batch", {"root": data_root, "export_root_override": export_root, "batch_id": "batch-1"}),
        (
            "start_continuous_process",
            {
                "interval_seconds": 9,
                "cycles": 4,
                "seed": 202,
                "scale": 1,
                "infinite": False,
                "root": data_root,
                "export_root": export_root,
            },
        ),
        ("request_continuous_stop", {"root": data_root}),
    ]
