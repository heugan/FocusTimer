"""The use cases of the timer, the Tasks and the Work log (ADR-0010).

`FocusTimer` has one method per use case. It owns the logging rules of SPEC-009 and
writes through a `WorkLogSink`. The UI calls these methods and renders `state`; the
contract scenarios in `contract/` drive the same methods (ADR-0011).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, fields, replace
from datetime import datetime

from ..domain.session import POMODORO, STEP_LETTERS, PomodoroSession, whole_seconds
from ..domain.settings import Settings
from ..domain.tasks import TaskBoard
from ..domain.worklog import format_line, minutes_text
from .ports import Attention, Clock, FolderOpener, SettingsStore, SoundOutput, WallClock, WorkLogSink


@dataclass(frozen=True)
class TimerState:
    """What the UI shows. The field names are those of `contract/README.md`."""

    mode: str  # "pomodoro", "short" or "long"
    running: bool
    paused: bool  # some time has run, the countdown is stopped and the Period has not Finished
    finished: bool
    remaining: int  # whole seconds, rounded up as the timer shows them
    duration: int  # seconds in the current Period
    elapsed_seconds: int
    elapsed_minutes: int  # whole active minutes, as Done and Stopped log them
    progress_percent: int
    finished_pomodoros: int
    steps: str  # the Cycle, e.g. "PSPSPSPL"
    step_index: int
    upcoming_mode: str  # the Mode that "Next: …" names
    task: str
    note: str
    asking_note: bool  # the Interruption panel asks "Where were you?"
    # Not in the contract: a float, for drawing the progress bar smoothly
    progress: float


class FocusTimer:
    def __init__(self, settings_store: SettingsStore, work_log: WorkLogSink, sound: SoundOutput,
                 attention: Attention, folder_opener: FolderOpener | None = None, *,
                 clock: Clock = time.monotonic, wall_clock: WallClock = datetime.now):
        self._settings_store = settings_store
        self._settings = settings_store.load()
        self._work_log = work_log
        self._sound = sound
        self._attention = attention
        self._folder_opener = folder_opener
        self._clock = clock
        self._wall_clock = wall_clock
        self._session = PomodoroSession(self._settings, clock)
        self._tasks = TaskBoard()
        self._asking_note = False
        self._sound_until: float | None = None

    # --- read-only state
    @property
    def settings(self) -> Settings:
        """A copy of the current settings."""
        return replace(self._settings)

    @property
    def state(self) -> TimerState:
        s = self._session
        duration = int(s.duration())
        remaining = whole_seconds(s.remaining)
        elapsed = duration - remaining
        steps, index = s.cycle_steps()
        return TimerState(
            mode=s.mode,
            running=s.running,
            paused=not s.running and not s.finished and s.started,
            finished=s.finished,
            remaining=remaining,
            duration=duration,
            elapsed_seconds=elapsed,
            elapsed_minutes=s.elapsed_minutes(),
            progress_percent=elapsed * 100 // duration,
            finished_pomodoros=s.finished_pomodoros,
            steps="".join(STEP_LETTERS[m] for m in steps),
            step_index=index,
            upcoming_mode=s.upcoming_mode(),
            task=self._tasks.task,
            note=self._tasks.note,
            asking_note=self._asking_note,
            progress=s.progress(),
        )

    @property
    def sound_playing(self) -> bool:
        return self._sound_until is not None and self._clock() < self._sound_until

    @property
    def can_open_log_folder(self) -> bool:
        return self._folder_opener is not None and self._folder_opener.available

    # --- timer use cases
    def start(self) -> None:
        """Start the Period. After a Finished Period, go to the next Step and start it."""
        self._run()

    def resume(self) -> None:
        """Resume a paused Period."""
        self._run()

    def pause(self) -> None:
        s = self._session
        if not s.running:
            return
        self.stop_sound()
        s.pause()
        if self._settings.work_log and s.mode == POMODORO:
            self._asking_note = True  # an Interruption: ask "Where were you?"

    def reset(self) -> None:
        self._leave_period()
        self._session.reset()
        self._tasks.clear_note()

    def skip(self) -> None:
        """Leave a Period that has not Finished. Skip and Next are the same button."""
        self._advance()

    def next(self) -> None:
        """Move on from a Finished Period to the following Step and start it."""
        self._advance()

    def select_mode(self, mode: str) -> None:
        self._leave_period()
        self._session.set_mode(mode)
        self._tasks.clear_note()

    def tick(self) -> bool:
        """Poll the countdown. Return True once, when the running Period Finishes."""
        s = self._session
        if not s.tick():
            return False
        if self._settings.work_log and s.mode == POMODORO:
            self._log("Done", minutes_text(s.elapsed_minutes(), self._tasks.task))
            self._tasks.clear_note()
        if not self.play_sound():
            self._attention.bell()
        self._attention.bring_to_front()
        return True

    # --- Task use cases
    def edit_task(self, text: str) -> None:
        """The Task text while it is being typed. It is committed by `set_task`."""
        self._tasks.edit(text)

    def set_task(self, text: str) -> None:
        """Commit the Task (Enter or leaving the field). A change while a Pomodoro runs is a Switch."""
        self._tasks.edit(text)
        self._commit_task()

    def complete_task(self) -> bool:
        """Mark the current Task Completed and clear it. Return False if there was no Task."""
        task = self._tasks.complete()
        if task:
            self._log("Complete", task)
        return bool(task)

    def save_note(self, text: str) -> None:
        """Close the Interruption panel and keep its Note."""
        self._log("Pause", self._tasks.set_note(text))
        self._asking_note = False

    def cancel_note(self) -> None:
        """Close the Interruption panel without a Note."""
        if self._asking_note:
            self.save_note("")

    # --- settings
    def apply_settings(self, new: Settings) -> bool:
        """Use new settings at once. Return False if nothing changed."""
        if new == self._settings:
            return False
        s = self._session
        old_duration = s.duration()
        for f in fields(Settings):
            setattr(self._settings, f.name, getattr(new, f.name))
        if not self._settings.work_log:
            self._asking_note = False
        # Show a new duration right away if the timer hasn't been started in this period
        if not s.running and not s.finished and s.remaining == old_duration:
            s.reset()
        return True

    def save_settings(self) -> None:
        self._settings_store.save(self.settings)

    # --- sound and the log folder
    def prepare_sound(self) -> None:
        st = self._settings
        self._sound.prepare(st.sound, st.sound_seconds, st.volume)

    def play_sound(self) -> bool:
        self.stop_sound()
        st = self._settings
        if not self._sound.play(st.sound, st.sound_seconds, st.volume):
            return False
        self._sound_until = self._clock() + st.sound_seconds
        return True

    def stop_sound(self) -> None:
        if self.sound_playing:
            self._sound.stop()
        self._sound_until = None

    def open_log_folder(self) -> None:
        if self.can_open_log_folder:
            self._folder_opener.open()

    # --- rules shared by the use cases
    def _run(self) -> None:
        s = self._session
        if s.running:
            return
        self.stop_sound()
        fresh = not s.started
        if s.finished:  # Start after time's up goes straight to the next period
            s.advance()
            fresh = True
        s.start()
        if self._settings.work_log and s.mode == POMODORO:
            if fresh:
                self._tasks.commit()
                self._log("Pomodoro", self._tasks.committed)
            else:
                self._commit_task()
                self._log("Resume")

    def _advance(self) -> None:
        finished = self._session.finished
        self._leave_period()
        self._session.advance()
        if finished:  # Next (after time's up) starts the following period right away; Skip doesn't
            self._session.start()
        self._tasks.clear_note()

    def _leave_period(self) -> None:
        """Before Reset, Skip, Next or a change of Mode: a started Pomodoro is Stopped."""
        s = self._session
        self.stop_sound()
        self.cancel_note()
        if s.mode == POMODORO and s.started and not s.finished:
            self._log("Stopped", minutes_text(s.elapsed_minutes(), self._tasks.task))

    def _commit_task(self) -> None:
        s = self._session
        if self._tasks.commit() and s.running and s.mode == POMODORO:
            self._log("Switch", self._tasks.committed)

    def _log(self, event: str, text: str = "") -> None:
        if self._settings.work_log:
            when = self._wall_clock()
            self._work_log.write(when, format_line(when, event, text))
