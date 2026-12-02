"""Check the actual publication environment without modifying it."""
import argparse, importlib.metadata, json, shutil, sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--browser',required=True,type=Path);a=ap.parse_args()
    report={'python':sys.version.split()[0],'packages':{},'browser':str(a.browser.resolve()),
            'browser_exists':a.browser.is_file(),'pdftoppm':shutil.which('pdftoppm')}
    for name in ['playwright','PyMuPDF','pypdf','fonttools','lxml','Pillow','brotli']:
        try:report['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:report['packages'][name]=None
    report['ready']=sys.version_info>=(3,11) and report['browser_exists'] and bool(report['pdftoppm']) and all(report['packages'].values())
    print(json.dumps(report,ensure_ascii=False,indent=2));sys.exit(0 if report['ready'] else 1)

if __name__=='__main__':main()
