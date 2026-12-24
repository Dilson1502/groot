"""Assembles the stages of the analysis."""

import functools
import pathlib
import pickle

import pandas as pd

from src.clients import database
from src.config import settings
from src.io.readers import result_tables as result_reader
from src.io.readers import source_data
from src.io.schemas import downloads
from src.io.schemas import modeling
from src.io.writers import result_tables as result_writer
from src.services import preparation
from src.services.experiments import base
from src.services.experiments import climate_contribution
from src.services.experiments import fixed_effects
from src.services.experiments import location
from src.services.experiments import other_data
from src.services.experiments import placebo
from src.services.pipeline import stages
from src.services.publishing import serving_dataset
from src.services.publishing.report import writer as report_writer

_PACKAGE = pathlib.Path(__file__).resolve().parents[2]
# Code that cannot change the result of the experiments.
_NOT_ANALYSIS = (
    "clients", "main.py", "io/schemas/serving.py", "io/schemas/serving.sql",
    "services/pipeline", "services/publishing")

EXPERIMENTS: tuple[base.Experiment, ...] = (
    climate_contribution.ClimateContribution(),
    climate_contribution.HyperparameterSensitivity(),
    placebo.Placebo(),
    fixed_effects.NationalVersusLocal(),
    other_data.OtherOpenData(),
    other_data.NationalProduction(),
    location.LocationValidation(),
)


class Pipeline:
    """Stages that follow the download, for given folders and data version."""

    def __init__(
        self, paths: settings.Paths, version: downloads.DataVersion,
        target: database.ServingDatabase,
    ):
        self._paths = paths
        self._version = version
        self._target = target
        self._writer = result_writer.ResultTableWriter(paths.results)
        self._prepared_path = paths.interim / "prepared.pkl"

    def stages(self) -> list[stages.Stage]:
        """Stages in order."""
        # A stage stays valid while neither its code nor its data change.
        analysis = (f"{stages.code_fingerprint(_PACKAGE, exclude=_NOT_ANALYSIS)} "
                    f"{self._version.content}")
        publishing = (f"{stages.code_fingerprint(_PACKAGE)} {self._version.content} "
                      f"{self._version.dates}")
        return [
            stages.Stage(
                "preparation and audit",
                (self._prepared_path, *map(self._writer.path, preparation.AUDIT_TABLES)),
                self._prepare, analysis),
            *(stages.Stage(
                e.name, tuple(map(self._writer.path, e.tables)),
                functools.partial(self._run_experiment, e), analysis) for e in EXPERIMENTS),
            stages.Stage("database load", (self._target,), self._load_database, publishing),
            stages.Stage("report", (self._paths.report,), self._write_report, publishing),
        ]

    @functools.cached_property
    def _prepared(self) -> modeling.PreparedData:
        # Own file, written by the preparation stage in this same folder.
        with self._prepared_path.open("rb") as file:
            return pickle.load(file)

    def _prepare(self) -> None:
        prepared = preparation.prepare(source_data.read(self._paths.raw))
        self._writer.write(prepared.audit)
        with self._prepared_path.open("wb") as file:
            pickle.dump(prepared, file)

    def _run_experiment(self, experiment: base.Experiment) -> None:
        self._writer.write(experiment.run(self._prepared.context))

    def _load_database(self) -> None:
        self._target.replace(
            serving_dataset.build(self._prepared, self._tables(), self._paths.raw))

    def _write_report(self) -> None:
        report_writer.write(self._paths, self._tables())

    def _tables(self) -> dict[str, pd.DataFrame]:
        return result_reader.read_all(self._paths.results)
