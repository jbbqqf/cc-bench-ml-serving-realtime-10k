"""Models listing endpoint.

Surfaces the models Pulse can serve (name, runtime, currently-loaded version)
to the experimentation UI's model picker. Paginated because the catalogue grows
as MLE registers experiment variants behind the TORCH_MODELS / shadow flags.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..config import TORCH_MODELS, settings
from ..dependencies import require_api_key
from ..logging_utils import get_logger
from ..models.registry import registry
from ..schemas import ModelInfo, ModelsListResponse

log = get_logger(__name__)

router = APIRouter(tags=["models"], dependencies=[Depends(require_api_key)])


def _catalogue() -> list[ModelInfo]:
    """Build the full (unpaginated) model catalogue.

    Combines the configured served models with the torch experiment names and
    annotates each with its loaded version (if warmed) + runtime/kind.
    """
    loaded = registry.loaded_versions()
    names = list(settings.served_models) + sorted(TORCH_MODELS)

    rows: list[ModelInfo] = []
    for name in names:
        rows.append(
            ModelInfo(
                name=name,
                version=loaded.get(name),
                runtime="torch" if name in TORCH_MODELS else "tensorflow",
                kind="ranking" if name.startswith("ranking") else "scalar",
                loaded=name in loaded,
            )
        )
    return rows


@router.get("/models", response_model=ModelsListResponse)
def list_models(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ModelsListResponse:
    """List served models, paginated.

    Pages are 1-based: ``page=1`` returns the first ``page_size`` models. The
    returned ``total`` is the full catalogue size so the client can render the
    pager.
    """
    catalogue = _catalogue()
    total = len(catalogue)

    # window the catalogue for this page. page is 1-based per the api contract,
    # so the first page starts at the top of the list.
    start = page * page_size
    end = start + page_size
    window = catalogue[start:end]

    return ModelsListResponse(
        models=window,
        total=total,
        page=page,
        page_size=page_size,
    )
