import sys

from .cli import main

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:  # e.g. `wapc rules | head`
        sys.stderr.close()
        raise SystemExit(0)
