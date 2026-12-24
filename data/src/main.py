"""Runs the whole pipeline: python -m src.main [--download-only]."""

import argparse
import logging

from src.clients import database
from src.config import settings
from src.services import ingestion
from src.services.pipeline import pipeline
from src.services.pipeline import stages

_LOG = logging.getLogger("pipeline")


def main() -> None:
    """Runs the pipeline with the options of the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download-only",
        action="store_true",
        help="stop after downloading the sources",
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    paths = settings.default_paths()
    version = ingestion.download_all(paths, refresh=settings.flag("REFRESH"))
    if arguments.download_only:
        return
    runner = stages.StageRunner(
        paths.interim / "stages", force=settings.flag("FORCE")
    )
    target = database.ServingDatabase(settings.database_url())
    runner.run(pipeline.Pipeline(paths, version, target).stages())
    _LOG.info("Analysis complete")


if __name__ == "__main__":
    main()
