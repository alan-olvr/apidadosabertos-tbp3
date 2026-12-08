import logging 
from bson.errors import InvalidDocument
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError, DuplicateKeyError

logger = logging.getLogger("api.errors")

def registrar_handlers_erro(app: FastAPI) -> None:
    @app.exception_handler(InvalidID)
    async def erro_object_id_invalido(_: Request, exc: InvalidID):

        return JSONResponse(
            status_code=400,
            content={
                "erro": "ID inválido.",
                "detalhes": f"O identificador informado não é um ObjectId válido (24 caracteres hexadecimais). ({exc})",},
        )

    @app.exception_handler(DuplicateKeyError)
    async def erro_chave_duplicada(_: Request, exc: DuplicateKeyError):
        return JSONResponse(
            status_code=409,
            content={
                "erro": "Conflito de duplicidade",
                "detalhe": "Já existe um documento cadastrado com essa chave ou nome único.",
            },
        )

    @app.exception_handler(PyMongoError)
    async def erro_mongodb(_: Request, exc: PyMongoError):
        logger.error("Falha na comunicação com o MongoDB: %s", exc)
        return JSONResponse(
            status_code=503,
            content={
                "erro": "Banco de dados indisponível",
                "detalhe": "Não foi possível conectar ou executar a operação no MongoDB no momento.",
            },
        )

    @app.exception_handler(RequestValidationError)
    async def erro_validacao(_: Request, exc: RequestValidationError):

        detalhes = [
            {
                "campo": "->".join(str(loc) for loc in err["loc"]),
                "mensagem": err["msg"],
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "erro": "Dados de entrada ou parâmetros inválidos",
                "detalhes": detalhes,
            },
        )