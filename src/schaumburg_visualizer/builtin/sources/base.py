from typing import Protocol, runtime_checkable

@runtime_checkable
class DataSource(Protocol):
    async def start(self):...
