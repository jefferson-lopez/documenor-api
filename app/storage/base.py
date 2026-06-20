from __future__ import annotations

from abc import ABC, abstractmethod


class FileStorage(ABC):
    @abstractmethod
    def save_encrypted_file(self, user_id: str, document_id: str, filename: str, content: bytes) -> str:
        raise NotImplementedError

    @abstractmethod
    def read_encrypted_file(self, file_url: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def delete_file(self, file_url: str | None) -> None:
        raise NotImplementedError
