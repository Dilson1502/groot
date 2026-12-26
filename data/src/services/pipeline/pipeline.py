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
from src.services.experiments import forecast
from src.services.experiments import horizons
from src.services.experiments import location
from src.services.experiments import other_data
from src.services.experiments import placebo
from src.services.pipeline import stages
from src.services.publishing import serving_dataset
from src.services.publishing.report import writer as report_writer

_PACKAGE = pathlib.Path(__file__).resolve().parents[2]
# Code that cannot change the result of the experiments.
_NOT_ANALYSIS = (
    "clients",
    "main.py",
    "io/schemas/serving.py",
    "services/pipeline",
    "services/publishing",
)

EXPERIMENTS: tuple[base.Experiment, ...] = (
    climate_contribution.ClimateContribution(),
    climate_contribution.HyperparameterSensitivity(),
    placebo.Placebo(),
    fixed_effects.NationalVersusLocal(),
    other_data.OtherOpenData(),
    other_data.NationalProduction(),
    location.LocationValidation(),
    forecast.NextYearForecast(),
    horizons.SeveralYearsForecast(),
)


class Pipeline:
    """Stages that follow the download, for given folders and data version."""

    def __init__(
        self,
        paths: settings.Paths,
        version: downloads.DataVersion,
        target: database.ServingDatabase,
    ) -> None:
        """Creates the pipeline.

        Args:
            paths: Project folders.
            version: Version of the raw data.
            target: Database that receives the processed data.
        """
        self._paths = paths
        self._version = version
        self._target = target
        self._writer = result_writer.ResultTableWriter(paths.results)
        self._prepared_path = paths.interim / "prepared.pkl"

    def stages(self) -> list[stages.Stage]:
        """Lists the stages in order.

        Returns:
            The stages, with the version for which they are valid.
        """
        # A stage stays valid while neither its code nor its data change.
        analysis = (
            f"{stages.code_fingerprint(_PACKAGE, exclude=_NOT_ANALYSIS)} "
            f"{self._version.content}"
        )
        publishing = (
            f"{stages.code_fingerprint(_PACKAGE)} {self._version.content} "
            f"{self._version.dates}"
        )
        return [
            stages.Stage(
                "preparation and audit",
                (
                    self._prepared_path,
                    *map(self._writer.locate, preparation.AUDIT_TABLES),
                ),
                self._prepare,
                analysis,
            ),
            *(
                stages.Stage(
                    e.name,
                    tuple(map(self._writer.locate, e.tables)),
                    functools.partial(self._run_experiment, e),
                    analysis,
                )
                for e in EXPERIMENTS
            ),
            stages.Stage(
                "database load",
                (self._target,),
                self._load_database,
                publishing,
            ),
            stages.Stage(
                "report",
                report_writer.outputs(self._paths),
                self._write_report,
                publishing,
            ),
        ]

    @functools.cached_property
    def _prepared(self) -> modeling.PreparedData:
        # Own file, written by the preparation stage in this same folder.
        """Data written by the preparation stage."""
        with self._prepared_path.open("rb") as file:
            return pickle.load(file)

    def _prepare(self) -> None:
        """Prepares the data and writes the audit tables."""
        prepared = preparation.prepare(source_data.read(self._paths.raw))
        self._writer.write(prepared.audit)
        with self._prepared_path.open("wb") as file:
            pickle.dump(prepared, file)

    def _run_experiment(self, experiment: base.Experiment) -> None:
        """Runs an experiment and writes its tables.

        Args:
            experiment: Experiment to run.
        """
        self._writer.write(experiment.run(self._prepared.context))

    def _load_database(self) -> None:
        """Loads the processed data into the database."""
        self._target.replace(
            serving_dataset.build(
                self._prepared, self._tables(), self._paths.raw
            )
        )

    def _write_report(self) -> None:
        """Writes the report and the document of the research."""
        report_writer.write(self._paths, self._tables())

    def _tables(self) -> dict[str, pd.DataFrame]:
        """Reads the delivered tables back.

        Returns:
            The tables, by name.
        """
        return result_reader.read_all(self._paths.results)
