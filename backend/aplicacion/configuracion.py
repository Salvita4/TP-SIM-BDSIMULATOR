from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ARCHIVO_ENV = Path(__file__).resolve().parents[1] / ".env"


class Configuracion(BaseSettings):
    nombre_aplicacion: str = "DB Simulator API"
    entorno: str = "development"
    host: str = "0.0.0.0"
    puerto: int = 8000
    maximo_eventos: int = Field(default=2_000_000, ge=1)
    origenes_cors: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        # Ruta absoluta: funciona tanto desde la raíz como desde backend/.
        env_file=ARCHIVO_ENV,
        env_file_encoding="utf-8",
        env_prefix="APP_",
        extra="ignore",
    )

    @property
    def lista_origenes_cors(self) -> list[str]:
        return [
            origen.strip()
            for origen in self.origenes_cors.split(",")
            if origen.strip()
        ]


def obtener_configuracion() -> Configuracion:
    # No se cachea para que APP_MAXIMO_EVENTOS pueda cambiar sin reiniciar.
    return Configuracion()
