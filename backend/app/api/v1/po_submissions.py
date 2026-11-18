"""Principal officer portal — the combined contribution submission (remittance redesign, UAT 2026-11-08/18):
schedule(s) → payment + proof → new members' documents → one code → one acknowledgement.
Every route goes through the officer's employer links; other employers' submissions are 404."""
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core import storage
from app.core.database import get_db
from app.models.fund import Fund
from app.models.identity import User, UserRole
from app.schemas.portal import CodeIn, SubmissionOut, SubmissionPaymentIn, SubmissionStartIn
from app.services import portal, remittances, schedules, submissions

router = APIRouter(prefix="/po", tags=["principal officer portal"])

officer_only = require_roles(UserRole.principal_officer)
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _file(key: str | None, filename: str | None, content_type: str | None, missing: str) -> Response:
    if key is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, missing)
    safe = "".join(c for c in (filename or "file") if c.isalnum() or c in "._- ") or "file"
    return Response(content=storage.download_file(key), media_type=content_type or "application/octet-stream",
                    headers={"Content-Disposition": f'inline; filename="{safe}"', "Cache-Control": "no-store"})


@router.get("/schemes/{scheme_id}/submissions/draft", response_model=SubmissionOut | None)
def draft(scheme_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> dict | None:
    """The submission in progress for the employer, if any (one at a time)."""
    sub = submissions.draft_for(db, portal.require_officer_scheme(db, user, scheme_id))
    return submissions.detail(db, sub) if sub else None


@router.post("/schemes/{scheme_id}/submissions", response_model=SubmissionOut, status_code=status.HTTP_201_CREATED)
def start(scheme_id: uuid.UUID, payload: SubmissionStartIn, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> dict:
    scheme = portal.require_officer_scheme(db, user, scheme_id)
    return submissions.detail(db, submissions.start(db, user, scheme, payload.kind, payload.months))


@router.get("/submissions/{submission_id}", response_model=SubmissionOut)
def get(submission_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> dict:
    return submissions.detail(db, submissions.require(db, user, submission_id))


@router.get("/schedules/{schedule_id}/spreadsheet")
def spreadsheet(schedule_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> Response:
    """The draft's own lines as the spreadsheet (rates row, headings, Total formula, Status) to edit and upload back."""
    s = remittances.require_schedule(db, user, schedule_id)
    name, content = schedules.template_for(db, db.get(Fund, s.fund_id), s.scheme_id, s.contribution_month, s)
    return Response(content=content, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.put("/submissions/{submission_id}/payment", response_model=SubmissionOut)
def payment(submission_id: uuid.UUID, payload: SubmissionPaymentIn, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> dict:
    sub = submissions.require(db, user, submission_id)
    return submissions.detail(db, submissions.set_payment(db, user, sub, **payload.model_dump()))


@router.post("/submissions/{submission_id}/proof", response_model=SubmissionOut)
async def add_proof(submission_id: uuid.UUID, file: UploadFile = File(...), db: Session = Depends(get_db),
                    user: User = Depends(officer_only)) -> dict:
    sub = submissions.require(db, user, submission_id)
    return submissions.detail(db, submissions.attach_proof(db, user, sub, file.filename or "proof", await file.read()))


@router.get("/submissions/{submission_id}/proof")
def proof(submission_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> Response:
    sub = submissions.require(db, user, submission_id)
    return _file(sub.proof_storage_key, sub.proof_filename, sub.proof_content_type, "No proof of payment attached")


@router.post("/submissions/{submission_id}/documents", response_model=SubmissionOut)
async def add_documents(submission_id: uuid.UUID, file: UploadFile = File(...), db: Session = Depends(get_db),
                        user: User = Depends(officer_only)) -> dict:
    sub = submissions.require(db, user, submission_id)
    return submissions.detail(db, submissions.attach_documents(db, user, sub, file.filename or "documents", await file.read()))


@router.get("/submissions/{submission_id}/documents")
def documents(submission_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> Response:
    sub = submissions.require(db, user, submission_id)
    return _file(sub.documents_storage_key, sub.documents_filename, sub.documents_content_type, "No documents attached")


@router.post("/submissions/{submission_id}/submit", response_model=SubmissionOut)
def submit(submission_id: uuid.UUID, payload: CodeIn, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> dict:
    """Sends everything with the one-time code (see `POST /po/remit-code`)."""
    sub = submissions.require(db, user, submission_id)
    return submissions.detail(db, submissions.submit(db, user, sub, payload.code.strip()))


@router.post("/submissions/{submission_id}/cancel", response_model=SubmissionOut)
def cancel(submission_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(officer_only)) -> dict:
    return submissions.detail(db, submissions.cancel(db, user, submissions.require(db, user, submission_id)))
