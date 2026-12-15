"""FastAPI entry point for the data-processing rApp."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "sys_config.txt"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.sys_config = CONFIG_PATH.read_text(encoding="utf-8")
    yield


app = FastAPI(title="Data Processing rApp", lifespan=lifespan)


def main() -> None:
    ## Read Configurations
    ## Init modules
    


if __name__ == "__main__":
    main()

