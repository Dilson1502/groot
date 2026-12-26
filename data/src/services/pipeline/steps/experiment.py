"""Runs an experiment."""

from src.config import settings
from src.io.readers import prepared_data
from src.io.writers import result_tables
from src.services.experiments import base


def run(paths: settings.Paths, experiment: base.Experiment) -> None:
    """Runs an experiment and writes its tables.

    Args:
        paths: Project folders.
        experiment: Experiment to run.
    """
    context = prepared_data.read(paths.prepared).context
    result_tables.ResultTableWriter(paths.results).write(
        experiment.run(context)
    )
