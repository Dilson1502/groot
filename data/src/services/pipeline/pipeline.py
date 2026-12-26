"""Assemble the stages of the analysis."""

from collections.abc import Callable
import functools
import pathlib

from src.clients import database
from src.config import settings
from src.io import raw_files
from src.io.readers import result_tables as result_reader
from src.io.readers import source_code
from src.io.schemas import downloads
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
from src.services.pipeline import stages as stages_lib
from src.services.pipeline.steps import experiment as experiment_step
from src.services.pipeline.steps import load as load_step
from src.services.pipeline.steps import prepare as prepare_step
from src.services.pipeline.steps import report as report_step
from src.services.publishing.report import writer as report_writer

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


def summarize_code(step: Callable[..., None], *arguments: object) -> str:
    """Summarize the code that a step runs, and the libraries.

    Args:
        step: Function that does the work.
        *arguments: What it receives. The code of their classes counts too.

    Returns:
        Text that changes when any of it does.
    """
    modules = {step.__module__, *(type(a).__module__ for a in arguments)}
    return " ".join([
        source_code.compute_fingerprint(*sorted(modules)),
        source_code.summarize_libraries(),
    ])


class Pipeline:
    """List the stages after the download, for some folders and data version."""

    def __init__(
        self,
        paths: settings.Paths,
        version: downloads.DataVersion,
        target: database.ServingDatabase,
    ) -> None:
        """Create the pipeline.

        Args:
            paths: Project folders.
            version: Version of the raw data.
            target: Database that receives the processed data.
        """
        self._paths = paths
        self._version = version
        self._target = target
        self._writer = result_writer.ResultTableWriter(paths.results)

    def list_stages(self) -> list[stages_lib.Stage]:
        """List the stages in order.

        Returns:
            The stages, with what each one depends on.
        """
        paths, tables = self._paths, self._locate_tables
        delivered = result_reader.list_files(paths.results)
        raw = f"{self._version.content} {self._version.dates}"
        return [
            self._describe_stage(
                "preparation and audit",
                (paths.prepared, *tables(preparation.AUDIT_TABLES)),
                prepare_step.run,
                data=self._version.content,
            ),
            *(
                self._describe_stage(
                    e.name,
                    tables(e.tables),
                    experiment_step.run,
                    e,
                    inputs=(paths.prepared,),
                    # Include its settings, such as the number of repetitions.
                    data=repr(sorted(vars(e).items())),
                )
                for e in EXPERIMENTS
            ),
            self._describe_stage(
                "database load",
                (self._target,),
                load_step.run,
                self._target,
                inputs=(paths.prepared, *delivered),
                data=raw,
            ),
            self._describe_stage(
                "report",
                report_writer.list_outputs(paths),
                report_step.run,
                inputs=(
                    *delivered,
                    paths.raw / raw_files.UNAVAILABLE_SOURCES,
                    paths.raw / raw_files.STALE_FILES,
                ),
                data=raw,
            ),
        ]

    def _describe_stage(
        self,
        name: str,
        outputs: tuple[stages_lib.Output, ...],
        step: Callable[..., None],
        *arguments: object,
        data: str,
        inputs: tuple[pathlib.Path, ...] = (),
    ) -> stages_lib.Stage:
        """Describe a stage, whose code is found from what it runs.

        Args:
            name: Name shown in the log.
            outputs: What it produces.
            step: Function that does the work. It receives the folders first.
            *arguments: The rest of what it receives.
            data: Version of what it uses that is neither code nor `inputs`.
            inputs: Files of earlier stages that it reads.

        Returns:
            The stage.
        """
        return stages_lib.Stage(
            name,
            outputs,
            functools.partial(step, self._paths, *arguments),
            f"{summarize_code(step, self._paths, *arguments)} {data}",
            inputs,
        )

    def _locate_tables(
        self, names: tuple[str, ...]
    ) -> tuple[pathlib.Path, ...]:
        """Locate some result tables.

        Args:
            names: Names of the tables.

        Returns:
            Their files.
        """
        return tuple(map(self._writer.locate, names))
