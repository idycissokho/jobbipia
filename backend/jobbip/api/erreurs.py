"""Refus d'une valeur que le schéma ne peut pas juger seul : même forme de réponse que ses refus (422)."""


class ErreurDeChamp(Exception):
    def __init__(self, champ: str, message: str) -> None:
        super().__init__(message)
        self.champ = champ
        self.message = message
