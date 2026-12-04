import argparse

from config.settings import get_settings
from database.repository import Repository
from jobs.sync_tomticket import SyncJob


def main() -> None:
    parser = argparse.ArgumentParser(description="Ticket Manager AI")
    parser.add_argument("--incremental", action="store_true", help="Sincroniza apenas registros alterados recentemente")
    args = parser.parse_args()

    settings = get_settings()
    repository = Repository(settings.database_path)
    job = SyncJob(settings, repository)

    try:
        count = job.run(incremental=args.incremental)
    except Exception as exc:
        print(f"Falha na sincronização: {exc}")
        raise SystemExit(1)

    print(f"Sincronização concluída: {count} chamado(s) processado(s)")


if __name__ == "__main__":
    main()
