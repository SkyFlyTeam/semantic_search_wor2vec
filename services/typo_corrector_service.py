from services.service import Service


class TypoCorrectorService(Service[list[str], list[str]]):
    # TODO: método de correção a definir (confirmar no repositório do professor).
    def execute(self, input: list[str]) -> list[str]:
        return input
