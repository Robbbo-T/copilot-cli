import json
import os
import subprocess
import sys
import tempfile


def create_sample_png(path: str):
    # minimal 1x1 PNG bytes
    data = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
        b"\x00\x00\x00\nIDATx\x9cc```\x00\x00\x00\x04\x00\x01\x0d\n\x2dB\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    with open(path, 'wb') as f:
        f.write(data)


def run_script(args, cwd=None):
    cmd = [sys.executable, os.path.join('scripts', 'attach_image.py')] + args
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, text=True)
    return proc


def test_inline_output_for_valid_image(tmp_path):
    img = tmp_path / 'img.png'
    create_sample_png(str(img))

    proc = run_script([str(img), '--format', 'json', '--inline'], cwd=os.getcwd())
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert 'files' in out
    assert out['files'][0]['type'] == 'inline'
    assert out['files'][0]['data'].startswith('data:image/')


def test_missing_file_reports_error(tmp_path):
    missing = tmp_path / 'nope.png'
    proc = run_script([str(missing), '--format', 'json', '--inline'], cwd=os.getcwd())
    # script returns code 2 when file not found
    assert proc.returncode == 2
    out = json.loads(proc.stdout)
    assert out['files'][0]['error'] == 'not_found'
