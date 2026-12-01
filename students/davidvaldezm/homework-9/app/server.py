import argparse

import uvicorn
from sqlite_repository import SQLiteRepository
from src.main import create_app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--database", default=".runtime/tasks.sqlite3")
    args = parser.parse_args()
    repository = SQLiteRepository(args.database)
    app = create_app(repository, start_monitor=False)
    app.get("/metrics")(repository.metrics)
    uvicorn.run(
        app, host="127.0.0.1", port=args.port, access_log=False, log_level="warning"
    )


if __name__ == "__main__":
    main()
