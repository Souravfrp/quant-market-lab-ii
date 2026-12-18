"""I compare complete regenerated numerical tables with the archived study."""
import argparse
from pathlib import Path
import pandas as pd
from src.robustness_study import verify_output

def compare(archive, rebuilt):
    archive, rebuilt=Path(archive),Path(rebuilt)
    verify_output(archive)
    verify_output(rebuilt)
    expected={p.name for p in archive.glob('*.csv')}
    actual={p.name for p in rebuilt.glob('*.csv')}
    if expected!=actual or not expected:
        raise ValueError('CSV inventory differs')
    for name in sorted(expected):
        pd.testing.assert_frame_equal(pd.read_csv(archive/name),pd.read_csv(rebuilt/name),
                                      check_exact=False,rtol=1e-8,atol=1e-12)
    print(f'Verified {len(expected)} complete numerical tables within declared tolerance.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('rebuilt')
    args=parser.parse_args()
    compare(args.archive,args.rebuilt)
