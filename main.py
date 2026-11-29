import logging

from fastapi import FastAPI

from src.excessoes.handlers import registrar_handlers
from src.routes.produtos_route import produtos_router

logging.basicConfig(level=logging.INFO)

app = FastAPI()
registrar_handlers(app)

app.include_router(produtos_router)

def main():
    print("Hello from coffe-machine!")


if __name__ == "__main__":
    main()
