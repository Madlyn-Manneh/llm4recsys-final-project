"""Rebuild and run the 433-user notebook workflow in a private working directory."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import nbformat
from nbclient import NotebookClient


HERE = Path(__file__).resolve().parent
COURSE_PREFIX = 'FAR_Trans_GSB_FKN_Final_433_v2/'
RECORDED_SCRATCH = '/tmp/llm4rec-session3-rq2'
HYBRID_SCRIPT = 'Madlyn_Manneh/final_session/team8_fill.py'
HYBRID_RECEIPT = 'Madlyn_Manneh/final_session/official_run.json'
NOTEBOOKS = (
    'prepare_defence433',
    'run_defence433_v2',
    'encoder_defence433_official',
    'hybrid_top20_defence433',
    'encoder_knowledge_defence433',
)


def team_file(commit, name):
    return subprocess.check_output(['git', 'show', f'{commit}:{name}'], cwd=HERE)


def stage_inputs(course_archive, far_trans, output):
    manifest_text = (HERE / 'input_checksums.json').read_bytes()
    manifest = json.loads(manifest_text)
    inputs = output / 'scratch/fkn-final-433-v1/inputs'
    inputs.mkdir(parents=True)
    with ZipFile(course_archive) as course, ZipFile(far_trans) as data:
        for name, expected in manifest.items():
            if name == 'FAR-Trans.zip':
                content = far_trans.read_bytes()
            elif name.startswith('official/'):
                content = course.read(COURSE_PREFIX + name.removeprefix('official/'))
            elif name == 'sources/hf-api.json':
                content = (HERE / 'hf-api.json').read_bytes()
            else:
                content = (HERE.parent / 'session4' / Path(name).name).read_bytes()
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError(f'Input checksum mismatch: {name}')
            target = inputs / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)

        protocol = json.loads((inputs / 'official/protocol.json').read_bytes())
        for filename in protocol['source_sha256']:
            data.extract('FAR-Trans/' + filename, inputs)
    (inputs / 'input-manifest.json').write_bytes(manifest_text)
    hybrid_inputs = output / 'scratch/data/defence433'
    hybrid_inputs.mkdir(parents=True)
    (hybrid_inputs / 'team8_fill.py').write_bytes(team_file('afca2498b20a837ecfd7a27854e0d9994e9b0d32', HYBRID_SCRIPT))
    (hybrid_inputs / 'team8_final_run.json').write_bytes(
        team_file('aec012167e9407fe27991a66b0b20cf4e2f4ffff', HYBRID_RECEIPT)
    )


def run_notebook(name, output, gpu, model_dir, prepare_only):
    book = nbformat.read(HERE / f'{name}.ipynb', as_version=4)
    parameters = book.cells[1]
    parameters.source = parameters.source.replace(RECORDED_SCRATCH, str(output / 'scratch'))
    if name == NOTEBOOKS[0]:
        if prepare_only:
            book.cells = book.cells[:3]
        else:
            parameters.source = parameters.source.replace(
                "model_path = scratch / 'models/Qwen3-1.7B-70d244cc'",
                f'model_path = Path({str(model_dir)!r})',
            )
    else:
        parameters.source = parameters.source.replace('requested_gpus = (0, 1, 2, 3)', f'requested_gpus = ({gpu},)')
    print(f'Running {name}', flush=True)
    NotebookClient(book, timeout=None, kernel_name='python3').execute(cwd=str(output))
    nbformat.write(book, output / 'executed' / f'{name}.ipynb')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--course-archive', required=True, type=Path)
    parser.add_argument('--far-trans-archive', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--model-dir', type=Path)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    course = args.course_archive.resolve(strict=True)
    far_trans = args.far_trans_archive.resolve(strict=True)
    if not args.prepare_only and (args.model_dir is None or not args.model_dir.is_dir()):
        parser.error('A local Qwen snapshot is required via --model-dir for GPU replay')
    model_dir = args.model_dir.resolve() if args.model_dir is not None else None
    os.umask(0o077)
    output.mkdir(parents=True)
    (output / 'executed').mkdir()
    stage_inputs(course, far_trans, output)
    names = NOTEBOOKS[:1] if args.prepare_only else NOTEBOOKS
    for name in names:
        run_notebook(name, output, args.gpu, model_dir, args.prepare_only)
    if not args.prepare_only:
        artifacts = output / 'scratch/fkn-final-433-v1/results'
        subprocess.run([
            sys.executable, str(HERE / 'evaluate_rankings.py'), '--package', str(course),
            '--data-dir', str(output / 'scratch/fkn-final-433-v1/inputs/FAR-Trans'),
            '--rankings', str(artifacts / 'rankings_433_private.zip'),
            '--receipt', str(artifacts / 'inference_receipt.json'),
            '--profiles', str(artifacts / 'profile_accounting.json'),
            '--output', str(output / 'official_433_metrics.json'),
        ], check=True)


if __name__ == '__main__':
    main()
