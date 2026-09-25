from typing import Protocol, runtime_checkable
import rerun.blueprint as rrb

@runtime_checkable
class View(Protocol):
    def blueprint(self) -> rrb.View:...
