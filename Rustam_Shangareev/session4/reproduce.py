"""Stage private course inputs and run the official FAR-Trans notebooks."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
NOTEBOOKS = (
    "prepare_official_inputs.ipynb",
    "run_official_rq2.ipynb",
    "evaluate_official_rq2.ipynb",
    "run_official_rq4.ipynb",
    "evaluate_official_rq4.ipynb",
)


def stage_inputs(course_archive, data_dir, work_dir):
    pins = json.loads((ROOT / "input_checksums.json").read_text(encoding="utf-8"))
    work_dir.mkdir(mode=0o700)
    with TemporaryDirectory(dir=work_dir, prefix="staging-") as name, ZipFile(course_archive) as archive:
        staged = Path(name)
        for path, expected in pins.items():
            group, filename = path.split("/", 1)
            out = staged / path
            out.parent.mkdir(parents=True, exist_ok=True)
            if group == "official":
                with archive.open("FAR_Trans_FKN_Final/" + filename) as source, out.open("xb") as dest:
                    shutil.copyfileobj(source, dest)
            else:
                source = (data_dir if group == "FAR-Trans" else ROOT) / filename
                shutil.copyfile(source, out)
            with out.open("rb") as source:
                actual = hashlib.file_digest(source, "sha256").hexdigest()
            if actual != expected:
                raise ValueError(f"SHA-256 mismatch for {path}")
        (staged / "input-manifest.json").write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")
        staged.rename(work_dir / "inputs")


def execute_notebooks(output_dir, prepare_only):
    import nbformat
    from nbclient import NotebookClient

    executed_dir = output_dir / "executed"
    executed_dir.mkdir()
    with TemporaryDirectory(prefix="fkn-kernel-") as name:
        kernel = Path(name) / "kernels" / "team8-replay"
        kernel.mkdir(parents=True)
        spec = {
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "Team 8 reproduction",
            "language": "python",
        }
        (kernel / "kernel.json").write_text(json.dumps(spec), encoding="utf-8")
        os.environ["JUPYTER_PATH"] = name
        for filename in NOTEBOOKS[:1] if prepare_only else NOTEBOOKS:
            book = nbformat.read(ROOT / filename, as_version=4)
            print(f"Running {filename}", flush=True)
            try:
                NotebookClient(
                    book, kernel_name="team8-replay", timeout=None,
                    resources={"metadata": {"path": str(output_dir)}},
                ).execute()
            finally:
                nbformat.write(book, executed_dir / filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course-archive", required=True, type=Path, help="Instructor's FAR_Trans_FKN_Final.zip")
    parser.add_argument("--data-dir", required=True, type=Path, help="Directory containing the four FAR-Trans CSVs")
    parser.add_argument("--model-dir", required=True, type=Path, help="Verified local Qwen3-1.7B snapshot")
    parser.add_argument("--output-dir", required=True, type=Path, help="New directory for private run artifacts")
    parser.add_argument("--prepare-only", action="store_true", help="Verify data, candidates and weights without CUDA")
    args = parser.parse_args()

    if sys.version_info < (3, 11):
        parser.error("use Python 3.11 or newer")
    if not args.model_dir.is_dir():
        parser.error("--model-dir must point to the local model snapshot")
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, mode=0o700, exist_ok=False)
    stage_inputs(args.course_archive, args.data_dir, output_dir / "work")
    (output_dir / "run_config.json").write_text(
        json.dumps({"model_dir": str(args.model_dir.resolve())}, indent=2) + "\n", encoding="utf-8",
    )
    execute_notebooks(output_dir, args.prepare_only)
    print(f"Results are in {output_dir / 'results'}")


if __name__ == "__main__":
    main()
