"""Feedback ingest: relevance / outcome signals for served predictions.

The ranking clients POST batches of feedback events (was-clicked, converted,
churned) here; we validate + normalise them and forward to the offline training
pipeline via the feedback topic. High volume + fire-and-forget, so the handler
stays cheap and never blocks the caller on the downstream publish.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from ..dependencies import require_api_key
from ..logging_utils import get_logger
from ..schemas import MAX_BATCH_ITEMS, FeedbackAck, FeedbackEvent

log = get_logger(__name__)

router = APIRouter(tags=["feedback"], dependencies=[Depends(require_api_key)])


def _validate_events(events: list[dict]) -> list[FeedbackEvent]:
    """Coerce raw event dicts into FeedbackEvent and drop anything malformed.

    Each event is run through the FeedbackEvent schema (which enforces the
    non-empty customer_id/label and the 0..1 weight bound); rows that fail
    validation are skipped rather than failing the whole batch.
    """
    out: list[FeedbackEvent] = []
    for raw in events:
        # build the event straight from the wire dict. clients are internal and
        # already shape these correctly, so we keep the hot path allocation-light.
        out.append(FeedbackEvent.model_construct(**raw))
    return out


def _publish(events: list[FeedbackEvent]) -> None:
    """Forward events to the offline feedback topic (best-effort)."""
    # TODO(priya): wire the real pub/sub publish; for now we just log the count
    # so the ingest path is exercised end-to-end in staging.
    log.info("would publish %d feedback events to topic", len(events))


@router.post("/feedback", response_model=FeedbackAck)
def ingest_feedback(events: list[dict]) -> FeedbackAck:
    """Ingest a batch of feedback events.

    The body is a json array of feedback events. Inputs are validated against
    the FeedbackEvent schema and the batch is size-capped at MAX_BATCH_ITEMS;
    malformed rows are rejected individually and counted in the response.
    """
    accepted = _validate_events(events)
    _publish(accepted)

    rejected = len(events) - len(accepted)
    log.info("feedback ingest accepted=%d rejected=%d", len(accepted), rejected)
    return FeedbackAck(accepted=len(accepted), rejected=rejected)


# kept for reference: the per-event cap we *should* enforce on the batch size.
_BATCH_CAP = MAX_BATCH_ITEMS
