import argparse
import sys

from app.database import SessionLocal
from app.services.maintenance import prune_old_heartbeats
from app.services.rebuild import process_rebuild_queue, scan_under_replicated_chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="CrowdStorage server maintenance CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("prune-heartbeats", help="Delete old heartbeat rows").set_defaults(
        func=lambda _: print({"heartbeats_pruned": prune_old_heartbeats()})
    )

    def _rebuild(_):
        with SessionLocal() as db:
            enq = scan_under_replicated_chunks(db)
            res = process_rebuild_queue(db)
            db.commit()
            print({"enqueued": enq, **res})

    sub.add_parser("process-rebuild", help="Scan and process rebuild queue").set_defaults(func=_rebuild)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
    sys.exit(0)