from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from agents.base import BaseAgent
from agents.schemas import AgentResult
from app.services.ingestion import load_dataframe
from app.services.profiling import detect_referential_issues, profile_dataframe


class DatasetProfilerAgent(BaseAgent):
    name = "dataset_profiler"
    allowed_tools = ("read_datasets", "compute_quality_statistics")

    def run(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])
        profiles = []
        frames: dict[str, pd.DataFrame] = {}
        warnings: list[str] = []
        for item in files:
            if item.get("file_kind") != "dataset" and item["extension"] not in {".csv", ".xlsx", ".json"}:
                continue
            try:
                df = load_dataframe(Path(item["storage_path"]), item["extension"])
                profile = profile_dataframe(df, item["original_filename"])
                profile["file_id"] = item["id"]
                profiles.append(profile)
                frames[item["original_filename"]] = df
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"Could not profile {item['original_filename']}: {exc}")

        cross = detect_referential_issues(frames)
        output = {
            "profiles": profiles,
            "cross_dataset_issues": cross,
            "dataset_count": len(profiles),
            "label": "Quality statistics were computed deterministically with Pandas. Original files were not modified.",
            "privacy_note": "Profiler logs store counts and column names, not full patient records.",
        }
        issue_count = sum(len(p["issues"]) for p in profiles) + len(cross)
        return AgentResult(
            agent_name=self.name,
            status="completed" if profiles else "failed",
            summary=f"Profiled {len(profiles)} dataset(s) and recorded {issue_count} quality finding(s).",
            output=output,
            warnings=warnings,
            source="deterministic",
        )
