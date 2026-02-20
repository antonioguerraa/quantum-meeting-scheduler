from __future__ import annotations

from abc import ABC, abstractmethod

from app.calendar_provider.interface import CalendarProvider
from .models import Recommendation


class Optimizer(ABC):
    """Abstract optimizer interface."""

    @abstractmethod
    def optimize(self, provider: CalendarProvider) -> list[Recommendation]:
        """Run optimization and return ranked recommendations."""
        ...
