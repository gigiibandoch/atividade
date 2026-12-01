import logging

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError

from database import executar_sql

app = FastAPI(title="API pets")


@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error("Erro no MySQL: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Não foi possível acessar o banco de dados."},
    )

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


# Rotas

@app.get("/pets")
def listar_pets():
    sql = "SELECT id, nome, especie, tutorId FROM pets ORDER BY id"
    pets = executar_sql(sql)

    return {
        "dados": [ representar_pet(pet) for pet in pets ]
    }

@app.get("/tutores")
def listar_tutores():
    sql = "SELECT id, nome, telefone FROM tutores ORDER BY id"
    tutores = executar_sql(sql)

    return {
        "dados": [ representar_tutor(tutor) for tutor in tutores ]
    }


@app.get("/pets/{pet_id}")
def consultar_pet(pet_id: int = Path(gt=0)):
    sql = "SELECT id, nome, especie, tutorId FROM pets WHERE id = %s"
    parametros = (pet_id,)
    pet = executar_sql(sql, parametros)

    if not pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    return {
        "dados": representar_pet(pet[0]),
    }

@app.get("/tutores/{tutor_id}")
def consultar_tutor(tutor_id: int = Path(gt=0)):
    sql = "SELECT id, nome, telefone FROM tutores WHERE id = %s"
    parametros = (tutor_id,)
    tutor = executar_sql(sql, parametros)

    if not tutor:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    return {
        "dados": representar_tutor(tutor[0]),
    }