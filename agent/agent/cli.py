import argparse
import asyncio
import getpass
import logging
import sys

from agent.client import ServerClient
from agent.runner import run_loop
from agent.state import load_credentials, load_permissions, save_credentials, save_permissions
from agent.telemetry import collect_telemetry, device_fingerprint, platform_name, storage_stats


def cmd_onboard(args: argparse.Namespace) -> None:
    email = args.email or input("Email: ")
    password = args.password or getpass.getpass("Password: ")
    free_gb, _ = storage_stats()
    default_alloc = max(1.0, min(args.allocate_gb or free_gb * 0.2, free_gb - 5))

    print(f"Detected ~{free_gb:.1f} GB free. Suggested allocation: {default_alloc:.1f} GB")
    if args.allocate_gb is None:
        raw = input(f"GB to allocate for network sharing [{default_alloc:.1f}]: ").strip()
        allocate_gb = float(raw) if raw else default_alloc
    else:
        allocate_gb = args.allocate_gb

    if allocate_gb > free_gb:
        print("Allocation exceeds free space.", file=sys.stderr)
        sys.exit(1)

    permissions = {
        "storage": True,
        "network_metrics": not args.no_network,
        "location_region": not args.no_location,
        "background_sync": True,
    }
    save_permissions(permissions)

    with ServerClient(agent_token="unused") as bootstrap:
        reg = bootstrap.register(email, password, device_fingerprint(), platform_name())
    save_credentials(reg["agent_id"], reg["agent_token"], email)

    with ServerClient(reg["agent_token"]) as client:
        client.set_allocation(allocate_gb)
    print("Onboarding complete. Agent id:", reg["agent_id"])
    print("Token saved to .agent_state/credentials.json")


def cmd_run(_: argparse.Namespace) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(run_loop())


def cmd_decommission(_: argparse.Namespace) -> None:
    creds = load_credentials()
    with ServerClient(creds["agent_token"]) as client:
        result = client.decommission()
    print("Decommissioned:", result)


def cmd_status(_: argparse.Namespace) -> None:
    creds = load_credentials()
    with ServerClient(creds["agent_token"]) as client:
        wallet = client.wallet()
        telemetry = collect_telemetry(load_permissions(), client.http)
    print("Agent:", creds["agent_id"])
    print("Wallet:", wallet)
    print("Telemetry sample:", telemetry)


def main() -> None:
    parser = argparse.ArgumentParser(description="CrowdStorage edge agent")
    sub = parser.add_subparsers(dest="command", required=True)

    onboard = sub.add_parser("onboard", help="Register agent and set storage allocation")
    onboard.add_argument("--email")
    onboard.add_argument("--password")
    onboard.add_argument("--allocate-gb", type=float)
    onboard.add_argument("--no-network", action="store_true")
    onboard.add_argument("--no-location", action="store_true")
    onboard.set_defaults(func=cmd_onboard)

    run = sub.add_parser("run", help="Run background heartbeat loop")
    run.set_defaults(func=cmd_run)

    status = sub.add_parser("status", help="Show wallet and telemetry snapshot")
    status.set_defaults(func=cmd_status)

    decom = sub.add_parser("decommission", help="Leave network and forfeit unvested credits")
    decom.set_defaults(func=cmd_decommission)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()