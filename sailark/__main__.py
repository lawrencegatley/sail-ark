"""Command line.

    python -m sailark serve [--port 8000] [--seed 1] [--load FILE]
    python -m sailark run --days 36500 [--seed 1] [--save FILE]
"""

from __future__ import annotations

import argparse
import time

from . import save as savefile
from .world import World


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sailark", description="Sail Ark")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="run the game server for the browser")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--seed", type=int, default=1)
    serve.add_argument("--load", help="start from a save file")

    run = sub.add_parser("run", help="run the simulation headless")
    run.add_argument("--days", type=int, required=True)
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--load", help="start from a save file")
    run.add_argument("--save", help="write the final world to this file")

    args = parser.parse_args(argv)
    world = savefile.load(args.load) if args.load else World.new(seed=args.seed)

    if args.command == "serve":
        import uvicorn

        from .server import create_app

        uvicorn.run(create_app(world), host=args.host, port=args.port)
        return 0

    start = time.perf_counter()
    world.step(args.days)
    elapsed = time.perf_counter() - start
    snap = world.snapshot()
    print(f"{snap['date']} (day {snap['day']}) after {args.days} days in {elapsed:.3f} s")
    print(f"ship docked at {world.ship.docked_at}, crew {world.ship.crew}")
    if args.save:
        savefile.save(world, args.save)
        print(f"saved to {args.save}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
