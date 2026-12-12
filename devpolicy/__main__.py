"""Emit a deterministic candidate Trends plan; does not run product code."""
import argparse, json
from .profiles.trends.adapter import prepare

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',choices=['trends'],required=True)
    p.add_argument('--revision',required=True)
    p.add_argument('--scope',required=True)
    args=p.parse_args()
    print(json.dumps(prepare(args.revision,args.scope),sort_keys=True,indent=2))
if __name__=='__main__':
    main()
