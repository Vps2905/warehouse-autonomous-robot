from __future__ import annotations

from dataclasses import dataclass, field


class TransientPLCError(RuntimeError):
    pass


@dataclass
class SimulatedPLC:
    """Records commands and can inject a retryable first-attempt failure."""

    fail_first_attempt: bool = False
    commands: list[dict] = field(default_factory=list)
    _attempts: dict[str, int] = field(default_factory=dict)

    def send(self, command: str, correlation_id: str) -> None:
        if any(row["correlation_id"] == correlation_id for row in self.commands):
            return  # Idempotent acknowledgement for an already executed command.
        attempt = self._attempts.get(correlation_id, 0) + 1
        self._attempts[correlation_id] = attempt
        if self.fail_first_attempt and attempt == 1:
            raise TransientPLCError("simulated PLC acknowledgement timeout")
        self.commands.append(
            {"command": command, "correlation_id": correlation_id, "attempt": attempt}
        )

