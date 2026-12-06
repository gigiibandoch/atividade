import logging

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from mysql.connector import Error as MySQLError

from database import executar_sql


app = FastAPI(title="API pets")


# Tratamento de erros do banco de dados

@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error(
        "Erro no MySQL: %s", exc
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Não foi possível acessar o banco de dados."
        },
    )


# Modelos para receber os dados

class Tutor(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    telefone: str | None = Field(default=None, max_length=20)


class Pet(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    especie: str = Field(min_length=1, max_length=100)
    tutorId: int | None = None


# Funções para representar os dados

def representar_pet(pet):
    return {
        "id": pet["id"],
        "nome": pet["nome"],
        "especie": pet["especie"],
        "tutorId": pet["tutorId"]
    }


def representar_tutor(tutor):
    return {
        "id": tutor["id"],
        "nome": tutor["nome"],
        "telefone": tutor["telefone"]
    }


# ROTAS DE LISTAGEM

@app.get("/pets")
def listar_pets():
    sql = """
        SELECT id, nome, especie, tutorId
        FROM pets
        ORDER BY id
    """

    pets = executar_sql(sql)

    return {
        "dados": [representar_pet(pet) for pet in pets]
    }


@app.get("/tutores")
def listar_tutores():
    sql = """
        SELECT id, nome, telefone
        FROM tutores
        ORDER BY id
    """

    tutores = executar_sql(sql)

    return {
        "dados": [representar_tutor(tutor) for tutor in tutores]
    }


# ROTAS DE CONSULTA POR ID

@app.get("/pets/{pet_id}")
def consultar_pet(pet_id: int = Path(gt=0)):
    sql = """
        SELECT id, nome, especie, tutorId
        FROM pets
        WHERE id = %s
    """

    pet = executar_sql(sql, (pet_id,))

    if not pet:
        raise HTTPException(
            status_code=404,
            detail="Pet não encontrado"
        )

    return {
        "dados": representar_pet(pet[0])
    }


@app.get("/tutores/{tutor_id}")
def consultar_tutor(tutor_id: int = Path(gt=0)):
    sql = """
        SELECT id, nome, telefone
        FROM tutores
        WHERE id = %s
    """

    tutor = executar_sql(sql, (tutor_id,))

    if not tutor:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado"
        )

    return {
        "dados": representar_tutor(tutor[0])
    }


# ROTAS DE CADASTRO

@app.post("/tutores", status_code=201)
def criar_tutor(tutor: Tutor):
    sql = """
        INSERT INTO tutores (nome, telefone)
        VALUES (%s, %s)
    """

    resultado = executar_sql(
        sql,
        (tutor.nome, tutor.telefone)
    )

    return {
        "mensagem": "Tutor cadastrado com sucesso!",
        "id": resultado["id"],
        "dados": {
            "nome": tutor.nome,
            "telefone": tutor.telefone
        }
    }


@app.post("/pets", status_code=201)
def criar_pet(pet: Pet):

    # Verifica se o tutor existe

    if pet.tutorId is not None:
        sql_tutor = """
            SELECT id
            FROM tutores
            WHERE id = %s
        """

        tutor = executar_sql(sql_tutor, (pet.tutorId,))

        if not tutor:
            raise HTTPException(
                status_code=404,
                detail="Tutor não encontrado"
            )

    sql = """
        INSERT INTO pets (nome, especie, tutorId)
        VALUES (%s, %s, %s)
    """

    resultado = executar_sql(
        sql,
        (pet.nome, pet.especie, pet.tutorId)
    )

    return {
        "mensagem": "Pet cadastrado com sucesso!",
        "id": resultado["id"],
        "dados": {
            "nome": pet.nome,
            "especie": pet.especie,
            "tutorId": pet.tutorId
        }
    }


# ROTAS DE EXCLUSÃO

@app.delete("/pets/{pet_id}")
def excluir_pet(pet_id: int = Path(gt=0)):
    sql = "DELETE FROM pets WHERE id = %s"

    resultado = executar_sql(sql, (pet_id,))

    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(
            status_code=404,
            detail="Pet não encontrado"
        )

    return {
        "mensagem": "Pet excluído com sucesso!"
    }


@app.delete("/tutores/{tutor_id}")
def excluir_tutor(tutor_id: int = Path(gt=0)):

    # Verifica se o tutor possui pets cadastrados

    sql_pets = """
        SELECT id
        FROM pets
        WHERE tutorId = %s
    """

    pets = executar_sql(sql_pets, (tutor_id,))

    if pets:
        raise HTTPException(
            status_code=409,
            detail="Não é possível excluir este tutor porque ele possui pets cadastrados."
        )

    sql = "DELETE FROM tutores WHERE id = %s"

    resultado = executar_sql(sql, (tutor_id,))

    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado"
        )

    return {
        "mensagem": "Tutor excluído com sucesso!"
    }
