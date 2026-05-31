from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import QThread, QTimer, pyqtSignal, QObject

from pixel_art_rebuilder.glue.restore_workflow import RestoreResult, RestoreWorkflow
from pixel_art_rebuilder.interfaces.algorithm import RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB, SourceInput


RESTORE_IDLE_MS = 1000


@dataclass(frozen=True, slots=True)
class RestoreParams:
    source: SourceInput
    palette: list[RGB]
    block_size_override: int | None
    settings: RestoreSettings

    @staticmethod
    def snapshot(
        source: SourceInput,
        palette: list[RGB],
        block_size_override: int | None,
        settings: RestoreSettings,
    ) -> RestoreParams:
        return RestoreParams(
            source=SourceInput(
                image=source.image.copy(),
                path=source.path,
                name=source.name,
            ),
            palette=list(palette),
            block_size_override=block_size_override,
            settings=settings,
        )


class _RestoreThread(QThread):
    completed = pyqtSignal(int, object)
    failed = pyqtSignal(int, str)

    def __init__(
        self,
        workflow: RestoreWorkflow,
        request_id: int,
        params: RestoreParams,
    ) -> None:
        super().__init__()
        self._workflow = workflow
        self._request_id = request_id
        self._params = params

    def run(self) -> None:
        try:
            result = self._workflow.restore(
                self._params.source,
                self._params.palette,
                block_size_override=self._params.block_size_override,
                settings=self._params.settings,
            )
            self.completed.emit(self._request_id, result)
        except Exception as exc:
            self.failed.emit(self._request_id, str(exc))


class RestoreBackgroundRunner(QObject):
    """防抖后在后台线程执行复原，避免阻塞界面。"""

    result_ready = pyqtSignal(int, object)
    restore_failed = pyqtSignal(int, str)
    restore_started = pyqtSignal(int)

    def __init__(self, workflow: RestoreWorkflow, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._workflow = workflow
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.setInterval(RESTORE_IDLE_MS)
        self._idle_timer.timeout.connect(self._on_idle_elapsed)

        self._request_id = 0
        self._latest_params: RestoreParams | None = None
        self._active_thread: _RestoreThread | None = None
        self._needs_rerun = False

    def schedule(self, params: RestoreParams) -> None:
        self._latest_params = params
        self._idle_timer.start()

    def cancel_schedule(self) -> None:
        self._idle_timer.stop()

    def run_immediately(self, params: RestoreParams) -> None:
        self._idle_timer.stop()
        self._latest_params = params
        self._start_restore()

    def is_busy(self) -> bool:
        return self._active_thread is not None and self._active_thread.isRunning()

    def shutdown(self, wait_ms: int = 5000) -> None:
        self._idle_timer.stop()
        thread = self._active_thread
        if thread is not None and thread.isRunning():
            thread.wait(wait_ms)

    def _on_idle_elapsed(self) -> None:
        if self._latest_params is None:
            return
        self._start_restore()

    def _start_restore(self) -> None:
        if self._latest_params is None:
            return
        if self.is_busy():
            self._needs_rerun = True
            return

        self._request_id += 1
        request_id = self._request_id
        params = self._latest_params
        self.restore_started.emit(request_id)

        thread = _RestoreThread(self._workflow, request_id, params)
        thread.completed.connect(self._on_thread_completed)
        thread.failed.connect(self._on_thread_failed)
        thread.finished.connect(thread.deleteLater)
        self._active_thread = thread
        thread.start()

    def _on_thread_completed(self, request_id: int, result: RestoreResult) -> None:
        if request_id != self._request_id:
            return
        self._active_thread = None
        self.result_ready.emit(request_id, result)
        self._maybe_rerun()

    def _on_thread_failed(self, request_id: int, message: str) -> None:
        if request_id != self._request_id:
            return
        self._active_thread = None
        self.restore_failed.emit(request_id, message)
        self._maybe_rerun()

    def _maybe_rerun(self) -> None:
        if not self._needs_rerun:
            return
        self._needs_rerun = False
        if self._latest_params is not None:
            self._start_restore()
