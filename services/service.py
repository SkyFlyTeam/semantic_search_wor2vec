from abc import ABC, abstractmethod
from typing import Generic, TypeVar

I = TypeVar("I")
O = TypeVar("O")


class Service(ABC, Generic[I, O]):
    @abstractmethod
    def execute(self, input: I) -> O: ...
