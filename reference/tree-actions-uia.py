"""Check Windows UI Automation on an isolated desktop, without sending desktop input."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from hidden_viewer import run_hidden

root = Path(__file__).resolve().parents[1]


def check(nodes, enabled, step):
    def roles(role):
        return [n for n in nodes if n['type'] == 'ControlType.'+role]
    assert not roles('CheckBox') and not roles('RadioButton'), 'unexpected hidden selector'
    assert [n['name'] for n in roles('Tree')] == ['Files']
    assert [n['name'] for n in roles('TreeItem')] == ['Alpha','Beta']
    owner = 'Beta' if step >= 6 else 'Alpha'
    buttons = [(n['owner'],n['name'],n['enabled']) for n in roles('Button')]
    assert buttons == ([(owner,'Edit',enabled),(owner,'Delete',enabled)] if step else []), buttons
    focus = [(n['type'],n['name'],n['enabled']) for n in nodes if n['focus']]
    if not step:
        expected = []
    elif step in (1,4,6):
        expected = [('ControlType.TreeItem',owner,True)]
    else:
        label = 'Edit' if enabled and step in (2,7) else 'Delete'
        expected = [('ControlType.Button',label,enabled)]
    assert focus == expected, (step,focus,expected)


def check_selection(nodes, single, step):
    role = 'ControlType.RadioButton' if single else 'ControlType.CheckBox'
    names = ['Studio'] + (['Files','Design'] if step >= 2 else []) + ['Mia Chen','Export']
    assert [n['name'] for n in nodes if n['type']=='ControlType.TreeItem'] == names
    controls = [n for n in nodes if n['type']==role]
    assert [(n['owner'],n['name'],n['enabled']) for n in controls] == [(v,v,True) for v in names]
    states = ['False' if single else 'Off']*len(names)
    if single and step >= 3:
        states[{3:1,4:1,5:2,6:0,7:0}[step]]='True'
    elif not single:
        if step==3:
            states[:2]=['Indeterminate','On']
        if step==6:
            states[:3]=['On']*3
    assert [n['state'] for n in controls]==states, (step,controls)
    focus=[(n['type'],n['name']) for n in nodes if n['focus']]
    if not step:
        expected=[]
    elif step < 3:
        expected=[('ControlType.TreeItem','Studio')]
    else:
        target='Studio' if step>=6 else 'Design' if single and step==5 else 'Files'
        expected=[(role,target)]
    assert focus==expected, (step,focus,expected)


def check_combined(nodes, step):
    selectors=[(n['owner'],n['name'],n['state']) for n in nodes if n['type']=='ControlType.CheckBox']
    assert selectors == [('Alpha','Alpha','On' if step==4 else 'Off'), ('Beta','Beta','Off')], selectors
    active=[(n['type'].split('.')[-1],n['name'],n['owner']) for n in nodes if n['focus']]
    expected=[[],[('TreeItem','Alpha','')],[('Button','Edit','Alpha')],[('Button','Delete','Alpha')],
              [('CheckBox','Alpha','Alpha')],[('CheckBox','Alpha','Alpha')],
              [('TreeItem','Beta','')],[('Button','Edit','Beta')]]
    assert active==expected[step],(step,active,expected[step])


def main():
    subprocess.run([sys.executable,'-I','tools/windows-lcd.py'],cwd=root,check=True)
    subprocess.run(['cargo','build','--manifest-path','verify/text-lcd/Cargo.toml',
                    '--bin','tree-lcd','--features','tree-uia','--locked',
                    '--target-dir','.local/text-cargo','-j','6'],cwd=root,check=True)
    out = Path(tempfile.mkdtemp(prefix='tree-uia-',dir=root/'.local'))
    print(out,flush=True)
    for mode in ['enabled','disabled','combined','single','multiple']:
        for rtl in [0,1]:
            run_hidden(shutil.which('pwsh'),'-NoProfile','-File',
                       root/'verify/tree-actions-uia.ps1',out,mode,rtl)
            for i in range(8):
                path = out/f'{mode}-{rtl}-{i}.json'
                nodes=json.loads(path.read_text('utf8'))
                if mode=='combined':
                    check_combined(nodes, i)
                elif mode in ('single','multiple'):
                    check_selection(nodes, mode=='single', i)
                else:
                    check(nodes, mode=='enabled', i)
            print(mode, 'RTL' if rtl else 'LTR', '8 UIA snapshots passed',flush=True)


if __name__ == '__main__':
    main()
