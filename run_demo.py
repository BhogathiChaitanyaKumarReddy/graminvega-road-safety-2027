"""One-command launcher for GraminVega Edge-AI PoC."""

import os
from pathlib import Path
import uvicorn
from src.video_gen import generate_all_scenarios


def main() -> None:
    root = Path(__file__).resolve().parent
    scenarios_dir = root / "data" / "scenarios"
    if not (scenarios_dir / "ground_truth.json").exists():
        print("[GraminVega] Generating realistic rural highway test scenarios...")
        generate_all_scenarios(scenarios_dir)
    port = int(os.environ.get("PORT", "8000"))
    print(f"[GraminVega] Starting Command Center at http://0.0.0.0:{port}")
    uvicorn.run("src.app:app", host="0.0.0.0", port=port, reload=False)


if __name__ == "__main__":
    main()
