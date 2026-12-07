from typing import Optional

from open_webui.models.models import (
    ModelForm,
    ModelModel,
    ModelResponse,
    ModelUserResponse,
    Models,
)
from open_webui.constants import ERROR_MESSAGES
from fastapi import APIRouter, Depends, HTTPException, Request, status


from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.access_control import has_permission
from open_webui.utils.rocket_acl import (
    model_for_viewer,
    require_read,
    require_write,
    sanitize_model_form_references,
)


from open_webui.utils.rocket_profile_image import normalize_profile_image_url

router = APIRouter()


async def _normalize_model_image(form_data: ModelForm) -> None:
    """GHSA-v2qm, GHSA-j6w6: meta.profile_image_url is a local path or a raster data URI."""
    meta = form_data.meta
    if meta is not None and meta.profile_image_url is not None:
        meta.profile_image_url = await normalize_profile_image_url(
            meta.profile_image_url
        )


###########################
# GetModels
###########################


@router.get("/", response_model=list[ModelUserResponse])
async def get_models(id: Optional[str] = None, user=Depends(get_verified_user)):
    if user.role == "admin":
        return Models.get_models()
    else:
        return Models.get_models_by_user_id(user.id)


###########################
# GetBaseModels
###########################


@router.get("/base", response_model=list[ModelResponse])
async def get_base_models(user=Depends(get_admin_user)):
    return Models.get_base_models()


############################
# CreateNewModel
############################


@router.post("/create", response_model=Optional[ModelModel])
async def create_new_model(
    request: Request,
    form_data: ModelForm,
    user=Depends(get_verified_user),
):
    if user.role != "admin" and not has_permission(
        user.id, "workspace.models", request.app.state.config.USER_PERMISSIONS
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ERROR_MESSAGES.UNAUTHORIZED,
        )

    existing = Models.get_model_by_id(form_data.id)
    if existing:
        # Importing over a model needs write access to it (GHSA-mqq6);
        # without it the model is not even visible (404 or 403).
        require_write(user, "model", existing)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERROR_MESSAGES.MODEL_ID_TAKEN,
        )

    # Base model and attached knowledge must be readable by the caller
    sanitize_model_form_references(user, form_data)

    await _normalize_model_image(form_data)

    model = Models.insert_new_model(form_data, user.id)
    if model:
        return model
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=ERROR_MESSAGES.DEFAULT(),
    )


###########################
# GetModelById
###########################


# Note: We're not using the typical url path param here, but instead using a query parameter to allow '/' in the id
@router.get("/model", response_model=Optional[ModelResponse])
async def get_model_by_id(id: str, user=Depends(get_verified_user)):
    model = require_read(user, "model", Models.get_model_by_id(id))
    # A reader without write access does not get the system prompt or params
    # (GHSA-h2cw, GHSA-jh9g).
    return model_for_viewer(user, model)


############################
# ToggelModelById
############################


@router.post("/model/toggle", response_model=Optional[ModelResponse])
async def toggle_model_by_id(id: str, user=Depends(get_verified_user)):
    require_write(user, "model", Models.get_model_by_id(id))
    model = Models.toggle_model_by_id(id)
    if model:
        return model
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=ERROR_MESSAGES.DEFAULT("Error updating model"),
    )


############################
# UpdateModelById
############################


@router.post("/model/update", response_model=Optional[ModelModel])
async def update_model_by_id(
    id: str,
    form_data: ModelForm,
    user=Depends(get_verified_user),
):
    require_write(user, "model", Models.get_model_by_id(id))
    sanitize_model_form_references(user, form_data)
    await _normalize_model_image(form_data)
    return Models.update_model_by_id(id, form_data)


############################
# DeleteModelById
############################


@router.delete("/model/delete", response_model=bool)
async def delete_model_by_id(id: str, user=Depends(get_verified_user)):
    require_write(user, "model", Models.get_model_by_id(id))
    return Models.delete_model_by_id(id)

@router.delete("/delete/all", response_model=bool)
async def delete_all_models(user=Depends(get_admin_user)):
    result = Models.delete_all_models()
    return result
