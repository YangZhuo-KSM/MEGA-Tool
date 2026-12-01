"""Extract outside the workspace and verify the actual executable, not Python source."""
import json
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

from PyInstaller.archive.readers import CArchiveReader
from streamlit.proto.Alert_pb2 import Alert
from streamlit.proto.BackMsg_pb2 import BackMsg
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
from websockets.sync.client import connect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from paris.desktop import healthy


def check_public_app(port):
    """Run the installed app through a real Streamlit session."""
    public_workspaces = ['德中对读', '页码索引', '版本比较', '术语分布', '原典问答']
    workspaces = None
    has_reader = False
    deadline = time.monotonic() + 45
    with connect(f'ws://127.0.0.1:{port}/_stcore/stream', subprotocols=['streamlit']) as session:
        rerun = BackMsg()
        rerun.rerun_script.SetInParent()
        session.send(rerun.SerializeToString())
        while True:
            message = ForwardMsg.FromString(session.recv(timeout=max(0, deadline-time.monotonic())))
            if message.HasField('script_finished'):
                assert message.script_finished == ForwardMsg.FINISHED_SUCCESSFULLY
                break
            if not message.delta.HasField('new_element'):
                continue
            element = message.delta.new_element
            assert not element.HasField('exception'), element.exception
            assert element.alert.format != Alert.ERROR, element.alert
            assert not element.HasField('metric'), 'Developer metrics rendered in the portable app'
            if element.radio.label == '工作区':
                workspaces = [option.split()[-1] for option in element.radio.options]
            if element.markdown.body.startswith('**德文原文**'):
                has_reader = True
            assert '-badge[' not in element.markdown.body, 'Review badge rendered in the portable reader'
    assert has_reader, 'The packaged reader did not render'
    assert workspaces == public_workspaces, workspaces


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive',default='dist/Mega2-Windows.zip')
    parser.add_argument('--report',default='tmp/exe-package-checks.json')
    args=parser.parse_args()
    staging=Path(tempfile.mkdtemp(prefix='Mega2-便携验收-'))
    with ZipFile(ROOT/args.archive) as archive:
        archive.extractall(staging)
    project=staging/'Mega2'
    exe=project/'Mega2.exe'
    for name in ('reader.css','binding.css','selection.js'):
        assert (project/'assets'/name).is_file(), f'Missing packaged asset: {name}'
    assert not any(project.rglob('dev_ui.py')), 'Developer UI source was packaged'
    assert not any(project.rglob('mega.local.json')), 'Local developer configuration was packaged'
    assert not (project/'data/sampling_plan.json').exists(), 'Sampling plan was packaged'
    bundled = CArchiveReader(exe).open_embedded_archive('PYZ.pyz')
    assert 'paris.dev_ui' not in bundled.toc, 'Developer UI was frozen into the executable'
    # The original launcher deliberately occupies 8501. This copy must avoid it.
    assert healthy(8501),'Start the original launcher before this conflict check'
    check=subprocess.run([str(exe),'--check'],cwd=project,timeout=95,creationflags=subprocess.CREATE_NO_WINDOW)
    assert check.returncode==0,'See the Windows temporary launcher error log'
    result=json.loads((project/'tmp/desktop/check.json').read_text(encoding='utf-8'))
    assert Path(result['root'])==project and ':8501/' not in result['url']
    assert not healthy(int(result['url'].split(':')[-1].strip('/')))
    assert not (project/'Asset_by_user').exists() and not (project/'data/reviews.json').exists()
    # A release must stay public even if it inherits a developer shell's environment.
    launcher=subprocess.Popen([str(exe),'--no-browser','--port','8513'],cwd=project,
                              env=dict(os.environ,MEGA_TOOL_DEVELOPER='1'),creationflags=subprocess.CREATE_NO_WINDOW)
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        assert launcher.poll() is None,'Portable launcher exited early'
        state_path=project/'tmp/desktop/instance.json'
        if state_path.exists() and healthy(8513): break
        time.sleep(.25)
    else: raise TimeoutError('Portable GUI did not become ready')
    before=json.loads(state_path.read_text(encoding='utf-8'))
    check_public_app(8513)
    duplicate=subprocess.run([str(exe),'--no-browser'],cwd=project,timeout=95,creationflags=subprocess.CREATE_NO_WINDOW)
    assert duplicate.returncode==0 and json.loads(state_path.read_text(encoding='utf-8'))==before
    assert healthy(8501),'Portable check interfered with the original server'
    report=dict(portable_root=str(project),staging=str(staging),launcher_pid=launcher.pid,
                server_pid=before['server_pid'],url='http://127.0.0.1:8513/',
                check_result=result,edition='public',duplicate='passed',port_conflict='passed',
                next_action='Inspect portable UI without PDFs, then run this exe with --stop')
    (ROOT/args.report).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
