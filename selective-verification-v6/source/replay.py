"""Run local analysis in a new directory; generated data stay local."""
from pathlib import Path
import argparse, hashlib, shutil, subprocess, sys
ROOT=Path(__file__).resolve().parent
EXPECTED="1ab427d790232d5194776754c52e8cceedc48acff30c443a5539b9a928e548f3"
a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--btos',type=Path);a.add_argument('--pilot-only',action='store_true');args=a.parse_args()
if not args.pilot_only:
    if args.btos is None or not args.btos.is_file(): a.error('Full replay requires authorized local frozen BTOS intervals.csv')
    if hashlib.sha256(args.btos.read_bytes()).hexdigest()!=EXPECTED: a.error('Frozen BTOS input hash mismatch')
out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
for d in ROOT.glob('PI_RAC_Stage*'):
    dst=out/d.name;dst.mkdir()
    for f in d.glob('*.py'): shutil.copyfile(f,dst/f.name)
def run(stage,name): subprocess.run([sys.executable,str(out/('PI_RAC_Stage'+stage)/name)],check=True)
run('13F1','test_policy.py');run('13F','external_pilot.py')
if not args.pilot_only:
    d=out/'PI_RAC_Stage10H';d.mkdir();shutil.copyfile(args.btos,d/'intervals.csv')
    for stage,name in [('13C','joint_states.py'),('13D','aggregate.py'),('13D','reservoir.py'),('13E','verify_selection.py'),('13F1','experiment.py'),('13G','reassess.py'),('13I1','refine.py')]: run(stage,name)
print('Local replay complete. Do not redistribute generated row-level files without clearance.')
