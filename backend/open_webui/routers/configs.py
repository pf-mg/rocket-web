from fastapi import APIRouter, Depends, Request, HTTPException
from pydantic import BaseModel, ConfigDict

from typing import Optional

from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.config import get_config, save_config
from open_webui.config import BannerModel



router = APIRouter()


############################
# ImportConfig
############################


class ImportConfigForm(BaseModel):
    config: dict


@router.post("/import", response_model=dict)
async def import_config(form_data: ImportConfigForm, user=Depends(get_admin_user)):
    save_config(form_data.config)
    return get_config()


############################
# ExportConfig
############################


@router.get("/export", response_model=dict)
async def export_config(user=Depends(get_admin_user)):
    return get_config()


############################
# Direct Connections Config
############################


class DirectConnectionsConfigForm(BaseModel):
    ENABLE_DIRECT_CONNECTIONS: bool


# As conexoes diretas foram removidas do Rocket Web. Os endpoints continuam so para
# que a tela atual de administracao funcione ate a tarefa 7.1: o valor enviado e
# aceito e descartado, e a resposta sempre traz o recurso desligado.
@router.get("/direct_connections", response_model=DirectConnectionsConfigForm)
async def get_direct_connections_config(request: Request, user=Depends(get_admin_user)):
    return {"ENABLE_DIRECT_CONNECTIONS": False}


@router.post("/direct_connections", response_model=DirectConnectionsConfigForm)
async def set_direct_connections_config(
    request: Request,
    form_data: DirectConnectionsConfigForm,
    user=Depends(get_admin_user),
):
    return {"ENABLE_DIRECT_CONNECTIONS": False}


############################
# ToolServers Config
############################


class ToolServerConnection(BaseModel):
    url: str
    path: str
    auth_type: Optional[str]
    key: Optional[str]
    config: Optional[dict]

    model_config = ConfigDict(extra="allow")


class ToolServersConfigForm(BaseModel):
    TOOL_SERVER_CONNECTIONS: list[ToolServerConnection]


@router.get("/tool_servers", response_model=ToolServersConfigForm)
async def get_tool_servers_config(request: Request, user=Depends(get_admin_user)):
    # Servidores de ferramentas foram removidos do Rocket Web.
    return {"TOOL_SERVER_CONNECTIONS": []}


@router.post("/tool_servers", response_model=ToolServersConfigForm)
async def set_tool_servers_config(
    request: Request,
    form_data: ToolServersConfigForm,
    user=Depends(get_admin_user),
):
    # Valor aceito e descartado: servidores de ferramentas foram removidos.
    return {"TOOL_SERVER_CONNECTIONS": []}


@router.post("/tool_servers/verify")
async def verify_tool_servers_config(
    request: Request, form_data: ToolServerConnection, user=Depends(get_admin_user)
):
    raise HTTPException(
        status_code=400,
        detail="Tool servers were removed from Rocket Web",
    )


############################
# CodeInterpreterConfig
############################
# A execucao de codigo foi removida do Rocket Web. Os campos continuam no formulario
# so para que a tela atual de administracao funcione ate a tarefa 7.1: os valores
# enviados sao aceitos e descartados, e a resposta sempre traz tudo desligado.
class CodeInterpreterConfigForm(BaseModel):
    ENABLE_CODE_EXECUTION: bool = False
    CODE_EXECUTION_ENGINE: str = ""
    CODE_EXECUTION_JUPYTER_URL: Optional[str] = None
    CODE_EXECUTION_JUPYTER_AUTH: Optional[str] = None
    CODE_EXECUTION_JUPYTER_AUTH_TOKEN: Optional[str] = None
    CODE_EXECUTION_JUPYTER_AUTH_PASSWORD: Optional[str] = None
    CODE_EXECUTION_JUPYTER_TIMEOUT: Optional[int] = None
    ENABLE_CODE_INTERPRETER: bool = False
    CODE_INTERPRETER_ENGINE: str = ""
    CODE_INTERPRETER_PROMPT_TEMPLATE: Optional[str] = None
    CODE_INTERPRETER_JUPYTER_URL: Optional[str] = None
    CODE_INTERPRETER_JUPYTER_AUTH: Optional[str] = None
    CODE_INTERPRETER_JUPYTER_AUTH_TOKEN: Optional[str] = None
    CODE_INTERPRETER_JUPYTER_AUTH_PASSWORD: Optional[str] = None
    CODE_INTERPRETER_JUPYTER_TIMEOUT: Optional[int] = None


def _code_execution_disabled() -> dict:
    return CodeInterpreterConfigForm().model_dump()


@router.get("/code_execution", response_model=CodeInterpreterConfigForm)
async def get_code_execution_config(request: Request, user=Depends(get_admin_user)):
    return _code_execution_disabled()


@router.post("/code_execution", response_model=CodeInterpreterConfigForm)
async def set_code_execution_config(
    request: Request, form_data: CodeInterpreterConfigForm, user=Depends(get_admin_user)
):
    # Valor aceito e descartado: a execucao de codigo foi removida.
    return _code_execution_disabled()


############################
# SetDefaultModels
############################
class ModelsConfigForm(BaseModel):
    DEFAULT_MODELS: Optional[str]
    MODEL_ORDER_LIST: Optional[list[str]]


@router.get("/models", response_model=ModelsConfigForm)
async def get_models_config(request: Request, user=Depends(get_admin_user)):
    return {
        "DEFAULT_MODELS": request.app.state.config.DEFAULT_MODELS,
        "MODEL_ORDER_LIST": request.app.state.config.MODEL_ORDER_LIST,
    }


@router.post("/models", response_model=ModelsConfigForm)
async def set_models_config(
    request: Request, form_data: ModelsConfigForm, user=Depends(get_admin_user)
):
    request.app.state.config.DEFAULT_MODELS = form_data.DEFAULT_MODELS
    request.app.state.config.MODEL_ORDER_LIST = form_data.MODEL_ORDER_LIST
    return {
        "DEFAULT_MODELS": request.app.state.config.DEFAULT_MODELS,
        "MODEL_ORDER_LIST": request.app.state.config.MODEL_ORDER_LIST,
    }


class PromptSuggestion(BaseModel):
    title: list[str]
    content: str


class SetDefaultSuggestionsForm(BaseModel):
    suggestions: list[PromptSuggestion]


@router.post("/suggestions", response_model=list[PromptSuggestion])
async def set_default_suggestions(
    request: Request,
    form_data: SetDefaultSuggestionsForm,
    user=Depends(get_admin_user),
):
    data = form_data.model_dump()
    request.app.state.config.DEFAULT_PROMPT_SUGGESTIONS = data["suggestions"]
    return request.app.state.config.DEFAULT_PROMPT_SUGGESTIONS


############################
# SetBanners
############################


class SetBannersForm(BaseModel):
    banners: list[BannerModel]


@router.post("/banners", response_model=list[BannerModel])
async def set_banners(
    request: Request,
    form_data: SetBannersForm,
    user=Depends(get_admin_user),
):
    data = form_data.model_dump()
    request.app.state.config.BANNERS = data["banners"]
    return request.app.state.config.BANNERS


@router.get("/banners", response_model=list[BannerModel])
async def get_banners(
    request: Request,
    user=Depends(get_verified_user),
):
    return request.app.state.config.BANNERS
