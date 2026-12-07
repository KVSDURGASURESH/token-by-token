"""Public package entrypoints must reject corruption and inconsistent counts."""
import hashlib,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
PACKAGE=Path(__file__).resolve().parents[1]/'episodes/09-kv-cache-quantization'
class Episode09Package(unittest.TestCase):
    def run_verifier(self,path,name):
        return subprocess.run([sys.executable,'-I',str(path/name)],capture_output=True,text=True)
    def test_documented_verifiers(self):
        for name in ('verify.py','verify-validity.py'):
            result=self.run_verifier(PACKAGE,name)
            self.assertEqual(result.returncode,0,result.stderr)
    def test_corrupt_science_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'copy';shutil.copytree(PACKAGE,p)
            f=p/'primary-32b-aggregate.json';f.write_text(f.read_text()+' ')
            self.assertNotEqual(self.run_verifier(p,'verify.py').returncode,0)
    def test_inconsistent_diagnostic_rejected_after_rehash(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'copy';shutil.copytree(PACKAGE,p)
            f=p/'publication-validity.json';d=json.loads(f.read_text());d['baseline_failures']['total_failed']=41
            f.write_text(json.dumps(d))
            manifest=p/'validity-manifest.json';m=json.loads(manifest.read_text())
            for item in m['files']:
                if item['file']==f.name:item['sha256']=hashlib.sha256(f.read_bytes()).hexdigest()
            manifest.write_text(json.dumps(m))
            self.assertNotEqual(self.run_verifier(p,'verify-validity.py').returncode,0)
if __name__=='__main__':unittest.main()
