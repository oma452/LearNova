"""Regression tests for the adversarial-audit fix pass.

Covers: provisioned teacher/parent signup with claim codes, email-token
purpose/expiry/single-use, chat session ownership, metrics guard, rate
limiting, upload caps, JWT claim requirements, teacher-rating create,
metrics pseudonymisation, and eval calibration guards.
"""

import hashlib
import importlib.util
import json
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import jwt as pyjwt
import pytest
from fastapi import HTTPException

from src.Api.Schemes.auth_schemes import UserSignUpModel
from src.Api.utils import JWTHandler, PasswordHandler, TokenSerializer
from src.Controllers.auth_controller import AuthController
from src.Helpers.config import get_settings

ROOT = Path(__file__).resolve().parents[1]


class FakeRepo:
    def __init__(self, users=()):
        self.users = list(users)

    async def get_by_email(self, email):
        return next((u for u in self.users if u.email == email), None)

    async def get_by_unique_id(self, unique_id):
        return next((u for u in self.users if u.unique_id == unique_id), None)

    async def create(self, **kwargs):
        user = SimpleNamespace(
            student_id=uuid.uuid4(),
            teacher_id=uuid.uuid4(),
            parent_id=uuid.uuid4(),
            admin_id=uuid.uuid4(),
            is_verified=False,
            **kwargs,
        )
        self.users.append(user)
        return user

    async def update(self, pk, **kwargs):
        for user in self.users:
            if pk in (user.student_id, user.teacher_id, user.parent_id, user.admin_id):
                for key, value in kwargs.items():
                    setattr(user, key, value)
                return user
        return None


def make_user(unique_id, email="user@example.com", name="Real User", password="secret1"):
    return SimpleNamespace(
        student_id=uuid.uuid4(),
        teacher_id=uuid.uuid4(),
        parent_id=uuid.uuid4(),
        admin_id=uuid.uuid4(),
        unique_id=unique_id,
        email=email,
        name=name,
        password_hash=PasswordHandler.hash_password(password),
        is_verified=True,
    )


def pending_user(unique_id, claim_code):
    user = make_user(
        unique_id,
        email=f"pending_{unique_id}@learnova.pending",
        name="Pending Registration",
        password=claim_code,
    )
    user.is_verified = False
    return user


def controller_with(repo):
    controller = AuthController(session=None)
    controller._get_repository_by_user_type = lambda user_type, allow_admin=False: repo
    controller.send_verification_email_async = lambda **kwargs: "task-1"
    controller.send_password_reset_email_async = lambda **kwargs: "task-2"
    return controller


def signup_data(unique_id, user_type, claim_code=None):
    return UserSignUpModel(
        email="new@example.com",
        password="secret1",
        confirm_password="secret1",
        first_name="New",
        last_name="User",
        user_unique_id=unique_id,
        user_type=user_type,
        claim_code=claim_code,
    )


async def test_teacher_self_signup_rejected():
    controller = controller_with(FakeRepo())
    with pytest.raises(HTTPException) as exc:
        await controller.signup_user(signup_data("11099", "teacher"))
    assert exc.value.status_code == 403


async def test_parent_for_other_student_rejected_without_provisioning():
    controller = controller_with(FakeRepo())
    with pytest.raises(HTTPException) as exc:
        await controller.signup_user(signup_data("P22001", "parent"))
    assert exc.value.status_code == 403


async def test_pending_teacher_claim_requires_code():
    repo = FakeRepo([pending_user("11001", "claim-code-123")])
    controller = controller_with(repo)
    with pytest.raises(HTTPException) as exc:
        await controller.signup_user(signup_data("11001", "teacher"))
    assert exc.value.status_code == 403
    with pytest.raises(HTTPException):
        await controller.signup_user(signup_data("11001", "teacher", claim_code="wrong"))
    result = await controller.signup_user(
        signup_data("11001", "teacher", claim_code="claim-code-123")
    )
    assert result["signup_type"] == "partial_record_completed"
    # Claim code is single-use: the stored hash is now the password hash.
    assert not PasswordHandler.verify_password("claim-code-123", repo.users[0].password_hash)


async def test_pending_parent_claim_works():
    repo = FakeRepo([pending_user("P22001", "parent-code")])
    result = await controller_with(repo).signup_user(
        signup_data("P22001", "parent", claim_code="parent-code")
    )
    assert result["user"]["unique_id"] == "P22001"


async def test_student_self_signup_still_allowed():
    result = await controller_with(FakeRepo()).signup_user(signup_data("22099", "student"))
    assert result["signup_type"] == "new_user_created"


async def test_login_unknown_prefix_and_pending_are_401():
    repo = FakeRepo([pending_user("11001", "claim-code-123")])
    controller = controller_with(repo)
    with pytest.raises(HTTPException) as exc:
        await controller.login_user("XXXXX", "secret1")
    assert exc.value.status_code == 401
    # Even knowing the claim code must not log a pending record in.
    with pytest.raises(HTTPException) as exc:
        await controller.login_user("11001", "claim-code-123")
    assert exc.value.status_code == 401


def _token(user, purpose):
    return TokenSerializer.create_url_safe_token(
        {
            "email": user.email,
            "unique_id": user.unique_id,
            "purpose": purpose,
            "pw": PasswordHandler.fingerprint(user.password_hash),
        }
    )


async def test_verification_token_cannot_reset_password():
    user = make_user("22001")
    controller = controller_with(FakeRepo([user]))
    with pytest.raises(HTTPException) as exc:
        await controller.confirm_password_reset(
            _token(user, "email_verification"), "newpass1", "newpass1"
        )
    assert exc.value.status_code == 400


async def test_password_reset_token_single_use():
    user = make_user("22001")
    controller = controller_with(FakeRepo([user]))
    token = _token(user, "password_reset")
    await controller.confirm_password_reset(token, "newpass1", "newpass1")
    assert PasswordHandler.verify_password("newpass1", user.password_hash)
    with pytest.raises(HTTPException):
        await controller.confirm_password_reset(token, "otherpass1", "otherpass1")


def test_email_token_expiry_enforced():
    token = TokenSerializer.create_url_safe_token({"purpose": "password_reset"})
    assert TokenSerializer.decode_url_safe_token(token, max_age=3600)
    assert TokenSerializer.decode_url_safe_token(token, max_age=-1) is None
    assert TokenSerializer.EMAIL_VERIFICATION_MAX_AGE == 24 * 3600
    assert TokenSerializer.PASSWORD_RESET_MAX_AGE == 3600


def test_jwt_refresh_lifetime_and_required_claims():
    refresh = JWTHandler.create_access_token({"unique_id": "22001"}, refresh=True)
    decoded = JWTHandler.decode_token(refresh)
    assert decoded["exp"] - decoded["iat"] == 7 * 24 * 3600
    settings = get_settings()
    for payload in (
        {"user": {}, "refresh": False},  # no exp/jti/iat
        {"user": {}, "refresh": False, "exp": 9999999999, "iat": 1},  # no jti
    ):
        forged = pyjwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        assert JWTHandler.decode_token(forged) is None


def test_password_byte_limit():
    with pytest.raises(ValueError):
        PasswordHandler.hash_password("x" * 73)
    assert (
        PasswordHandler.verify_password("x" * 73, PasswordHandler.hash_password("secret1")) is False
    )
    with pytest.raises(Exception):
        signup_data("22001", "student").model_copy(update={"password": "é" * 40})
        UserSignUpModel(
            email="a@example.com",
            password="é" * 40,  # 80 bytes
            confirm_password="é" * 40,
            first_name="New",
            last_name="User",
            user_unique_id="22001",
            user_type="student",
        )


def test_rate_limiter():
    from src.Api.rate_limit import check_rate_limit, reset_rate_limits

    reset_rate_limits()
    assert all(check_rate_limit("login", "1.2.3.4", limit=3) for _ in range(3))
    assert not check_rate_limit("login", "1.2.3.4", limit=3)
    assert check_rate_limit("login", "5.6.7.8", limit=3)  # per-IP
    reset_rate_limits()


def test_send_mail_endpoint_removed():
    from src.Api.routers.GeneralRoutes.auth_route import auth_router

    assert "/api/v1/auth/send_mail" not in {r.path for r in auth_router.routes}


def test_metrics_requires_admin_when_no_token_configured():
    from fastapi.testclient import TestClient

    from src.main import app, cors_allow_credentials

    assert cors_allow_credentials(["*"]) is False
    assert cors_allow_credentials(["http://localhost:3000"]) is True
    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/metrics").status_code == 403
    student = JWTHandler.create_access_token({"unique_id": "22001"})
    assert client.get("/metrics", headers={"Authorization": f"Bearer {student}"}).status_code == 403
    admin = JWTHandler.create_access_token({"unique_id": "ADMIN001"})
    assert client.get("/metrics", headers={"Authorization": f"Bearer {admin}"}).status_code == 200


class FakeRedis:
    def __init__(self):
        self.store = {}

    async def set(self, name, value, ex=None, nx=False):
        if nx and name in self.store:
            return None
        self.store[name] = value
        return True

    async def get(self, name):
        return self.store.get(name)

    async def delete(self, *names):
        for name in names:
            self.store.pop(name, None)

    async def expire(self, name, ttl):
        return True

    async def exists(self, name):
        return int(name in self.store)


async def test_chat_session_ownership():
    from src.Chatbot.ChatSessions.chat_sessions import ChatSessionManager
    from src.Controllers.chatbot_controller import ChatbotController

    manager = ChatSessionManager(FakeRedis())
    assert await manager.claim_session("s1", "22001") == "22001"
    assert await manager.claim_session("s1", "22002") == "22001"

    controller = ChatbotController.__new__(ChatbotController)
    controller.session_manager = manager
    from src.Api.Schemes.chatbot_schemes import ApprovalRequest

    with pytest.raises(PermissionError):
        await controller.handle_approval_decision(
            ApprovalRequest(session_id="s1", approved=True), current_unique_id="22002"
        )
    with pytest.raises(PermissionError):
        await controller.refresh_session("s1", "22002")
    with pytest.raises(ValueError):
        await controller.handle_approval_decision(
            ApprovalRequest(session_id="nope", approved=True), current_unique_id="22001"
        )


def test_session_id_capped():
    from src.Api.Schemes.chatbot_schemes import ChatRequest

    with pytest.raises(Exception):
        ChatRequest(message="hi", session_id="x" * 129)
    with pytest.raises(Exception):
        ChatRequest(message="hi", session_id="bad id!")


async def test_upload_caps():
    from src.utils.pdf_processor import PDFProcessor, TextChunker, UploadTooLargeError

    with pytest.raises(UploadTooLargeError):
        await PDFProcessor.extract_text_from_txt(b"x" * (PDFProcessor.MAX_EXTRACTED_CHARS + 1))
    import io

    from pypdf import PdfWriter

    writer = PdfWriter()
    for _ in range(PDFProcessor.MAX_PAGES + 1):
        writer.add_blank_page(100, 100)
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(UploadTooLargeError):
        await PDFProcessor.extract_text_from_pdf(buf.getvalue())
    original = TextChunker.MAX_CHUNKS
    TextChunker.MAX_CHUNKS = 2
    try:
        with pytest.raises(UploadTooLargeError):
            await TextChunker.chunk_text("word " * 5000, chunk_size=200, chunk_overlap=0)
    finally:
        TextChunker.MAX_CHUNKS = original


async def test_teacher_rating_create_kwargs():
    from src.Models.services.teacher_rating_service import TeacherRatingService

    created = {}

    class RatingRepo:
        async def get_rating_by_student_teacher_classroom(self, **kwargs):
            return None

        async def create(self, **kwargs):  # kwargs only, like BaseRepository
            created.update(kwargs)
            return SimpleNamespace(id=uuid.uuid4(), **kwargs)

        async def calculate_teacher_average_rating(self, teacher_id):
            return 4.5

    class TeacherRepo:
        async def get_by_id(self, teacher_id):
            return SimpleNamespace(teacher_id=teacher_id, rating=None)

        async def update(self, record_id, **kwargs):
            created["teacher_update"] = (record_id, kwargs)
            return SimpleNamespace(teacher_id=record_id, **kwargs)

    service = TeacherRatingService.__new__(TeacherRatingService)
    service.teacher_rating_repo = RatingRepo()
    service.teacher_repo = TeacherRepo()
    teacher_id = uuid.uuid4()
    rating = await service.submit_rating(
        student_id=uuid.uuid4(),
        teacher_id=teacher_id,
        classroom_id=uuid.uuid4(),
        rating_points=5,
    )
    assert rating.rating_points == 5
    assert created["teacher_update"] == (teacher_id, {"rating": 4.5})


def test_metrics_hash_is_keyed(monkeypatch):
    from src.Models.DBSchemes.Schemes.chat_metrics import hash_user_id

    plain = hashlib.sha256(b"learnova-metrics:22001").hexdigest()
    assert hash_user_id("22001") != plain  # dictionary attack on plain hash fails
    monkeypatch.setenv("METRICS_HASH_SECRET", "another-secret")
    assert hash_user_id("22001") != plain
    first = hash_user_id("22001")
    monkeypatch.setenv("METRICS_HASH_SECRET", "different-secret")
    assert hash_user_id("22001") != first


def _load_eval_module(name):
    sys.path.insert(0, str(ROOT / "eval"))
    spec = importlib.util.spec_from_file_location(name, ROOT / "eval" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_calibrate_threshold_degenerate_and_youden():
    run_answers = _load_eval_module("run_answers")
    skipped = run_answers.calibrate_threshold([(0.1, False), (0.9, False)])
    assert skipped["youden_j"] is None and "skipped" in skipped
    assert run_answers.calibrate_threshold([])["youden_j"] is None
    result = run_answers.calibrate_threshold([(0.1, False), (0.9, True)])
    assert "youden_j" in result and "f1" not in result


def test_stratified_sample_covers_strata():
    common = _load_eval_module("common")
    questions = json.loads(
        json.dumps(
            [
                {"language": lang, "answerable": ans, "id": f"{lang}-{ans}-{i}"}
                for lang, ans in (("en", True), ("ar", True), ("en", False), ("ar", False))
                for i in range(20)
            ]
        )
    )
    sample = common.stratified_sample(questions, 30)
    assert len(sample) == 30
    assert {q["language"] for q in sample} == {"en", "ar"}
    assert {q["answerable"] for q in sample} == {True, False}
