"""Rotas sem estado: nada é gravado em disco no servidor (compatível com a Vercel)."""
from __future__ import annotations

import json
from dataclasses import asdict

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.export.exporter import ExportError, export_docx
from app.export.paletas import PALETAS
from app.ingest.builder import apply_source, ingest_source, new_project
from app.ingest.split import IngestError
from app.ingest.template_static import static_preview_blocks
from app.model import Project
from app.numbering import renumber

router = APIRouter()
LIMITE = 4 * 1024 * 1024
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.post("/projetos", status_code=201)
def criar_projeto() -> Project:
    return new_project()


@router.post("/fontes")
async def enviar_fonte(arquivo: UploadFile = File(...), projeto: str = Form(...)):
    try:
        proj = Project.model_validate_json(projeto)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(400, "Projeto inválido") from exc
    dados = await arquivo.read()
    nome = arquivo.filename or "arquivo.docx"
    if len(dados) > LIMITE:
        return JSONResponse({"projeto": json.loads(projeto), "erro": "Arquivo acima de 4 MB"}, status_code=413)
    try:
        fonte, avisos = ingest_source(nome, dados)
    except IngestError as exc:
        return JSONResponse({"projeto": json.loads(proj.model_dump_json()), "erro": str(exc)}, status_code=422)
    novo = apply_source(proj, fonte, avisos)
    return {"projeto": json.loads(novo.model_dump_json()), "erro": None}


@router.post("/renumerar")
def renumerar(projeto: Project) -> Project:
    return renumber(projeto)


@router.post("/exportar")
def exportar(projeto: Project):
    try:
        data = export_docx(projeto)
    except ExportError as exc:
        raise HTTPException(409, str(exc)) from exc
    p = projeto.periodo
    nome = f"Notas_Explicativas_COMAER_{p.trimestre}T{p.ano}.docx"
    return Response(data, media_type=DOCX, headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.get("/paletas")
def paletas():
    return [asdict(p) | {"cores": {k: v for k, v in asdict(p).items() if k not in ("id", "nome")}}
            for p in PALETAS.values()]


@router.get("/estatico")
def estatico():
    return {k: [json.loads(b.model_dump_json()) for b in v] for k, v in static_preview_blocks().items()}
