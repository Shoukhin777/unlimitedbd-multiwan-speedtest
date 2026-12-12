# Created and owned by Shoukhin.
import argparse,json
from pathlib import Path
from core import run,execute
def main():
    p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--execute",action="store_true");a=p.parse_args()
    try:
        with Path(a.input).open("rb") as f:b=f.read(2097153)
        if len(b)>2097152:raise ValueError("input limit")
        d=json.loads(b.decode());print(json.dumps(execute(d) if a.execute else run(d),indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError):p.error("invalid authorized measurement configuration")
if __name__=="__main__":main()
