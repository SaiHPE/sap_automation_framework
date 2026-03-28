"""Application runtime state that is not persisted."""

from dataclasses import dataclass, field

from src.domain.models import ExecutionContext


@dataclass(slots=True)
class RuntimeSession:
    """In-memory execution context for the currently attached SAP profile."""

    execution_context: ExecutionContext = field(default_factory=ExecutionContext.disconnected)

    def set_context(self, context: ExecutionContext) -> ExecutionContext:
        self.execution_context = context
        return self.execution_context

    def clear(self) -> ExecutionContext:
        self.execution_context = ExecutionContext.disconnected()
        return self.execution_context
