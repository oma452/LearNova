import secrets
import string
from typing import Any, Dict

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .id_generation_service import IDGenerationService


class ParentRegistrationFlow:
    """
    Service for handling parent registration flow (Option A)

    Flow:
    1. Admin creates student account with unique ID (e.g., 22001)
    2. Admin provides parent with:
       - Student's unique ID (22001)
       - Temporary parent access code
    3. Parent visits registration page and enters:
       - Student's unique ID (22001)
       - Their email
       - Creates password
    4. System generates parent unique ID (P22001)
    5. Parent gets access to their child's analytics only
    """

    @staticmethod
    def generate_access_code(length: int = 8) -> str:
        """Generate a temporary access code for parent registration"""
        characters = string.ascii_uppercase + string.digits
        return "".join(secrets.choice(characters) for _ in range(length))

    @staticmethod
    async def create_parent_access_code(
        session: AsyncSession, student_unique_id: str
    ) -> Dict[str, Any]:
        """
        Create a temporary access code for parent registration

        Args:
            session: Database session
            student_unique_id: Student's unique ID
            admin_unique_id: Admin who is creating the code

        Returns:
            dict: Access code details
        """
        # Verify student exists
        student_result = await session.execute(
            text("SELECT student_id, name FROM students WHERE unique_id = :id"),
            {"id": student_unique_id},
        )
        student = student_result.fetchone()

        if not student:
            raise ValueError(f"Student with ID {student_unique_id} not found")

        access_code = ParentRegistrationFlow.generate_access_code(length=16)
        parent_unique_id = IDGenerationService.generate_parent_id(student_unique_id)

        # Provision a pending parent record holding only the claim-code
        # hash; signup/registration must present the code to claim it.
        from src.Api.utils import PasswordHandler

        existing = await session.execute(
            text("SELECT parent_id FROM parents WHERE unique_id = :id"),
            {"id": parent_unique_id},
        )
        if existing.fetchone():
            raise ValueError("Parent account already provisioned or registered")
        student_admin = await session.execute(
            text("SELECT admin_id FROM students WHERE unique_id = :id"),
            {"id": student_unique_id},
        )
        await session.execute(
            text(
                "INSERT INTO parents (parent_id, unique_id, name, email, password_hash,"
                " is_verified, admin_id) VALUES (gen_random_uuid(), :unique_id,"
                " 'Pending Registration', :email, :hash, false, :admin_id)"
            ),
            {
                "unique_id": parent_unique_id,
                "email": f"pending_{parent_unique_id}@learnova.pending",
                "hash": PasswordHandler.hash_password(access_code),
                "admin_id": student_admin.scalar_one(),
            },
        )
        await session.commit()

        return {
            "access_code": access_code,
            "student_unique_id": student_unique_id,
            "student_name": student.name,
            "parent_unique_id": parent_unique_id,
            "expires_in_hours": 48,  # Access code expires in 48 hours
        }

    @staticmethod
    async def register_parent(
        session: AsyncSession,
        student_unique_id: str,
        parent_email: str,
        parent_name: str,
        password_hash: str,
        access_code: str,
    ) -> Dict[str, Any]:
        """
        Register a parent using the access code flow

        Args:
            session: Database session
            student_unique_id: Student's unique ID from the access code
            parent_email: Parent's email address
            parent_name: Parent's full name
            password_hash: Hashed password
            access_code: Temporary access code provided by admin

        Returns:
            dict: Registration result
        """
        # Verify student exists
        student_result = await session.execute(
            text("SELECT student_id, admin_id FROM students WHERE unique_id = :id"),
            {"id": student_unique_id},
        )
        student = student_result.fetchone()

        if not student:
            raise ValueError(f"Student with ID {student_unique_id} not found")

        parent_unique_id = IDGenerationService.generate_parent_id(student_unique_id)

        # The parent must have been provisioned first; the access code
        # is checked against the stored claim-code hash.
        from src.Api.utils import PasswordHandler

        pending = await session.execute(
            text(
                "SELECT parent_id, password_hash FROM parents WHERE unique_id = :id"
                " AND email LIKE '%@learnova.pending'"
            ),
            {"id": parent_unique_id},
        )
        pending_row = pending.fetchone()
        if not pending_row or not PasswordHandler.verify_password(
            access_code, pending_row.password_hash
        ):
            raise ValueError("Invalid parent access code")
        email_clash = await session.execute(
            text("SELECT parent_id FROM parents WHERE email = :email"),
            {"email": parent_email},
        )
        if email_clash.fetchone():
            raise ValueError("Parent with this email already exists")

        parent_insert = await session.execute(
            text("""
                UPDATE parents SET name = :name, email = :email,
                    password_hash = :password_hash, is_verified = false
                WHERE parent_id = :parent_id
                RETURNING parent_id
            """),
            {
                "parent_id": pending_row.parent_id,
                "name": parent_name,
                "email": parent_email,
                "password_hash": password_hash,
            },
        )
        parent_id = parent_insert.scalar_one()

        # Create parent-student link
        await session.execute(
            text("""
                INSERT INTO parent_student_links (link_id, parent_id, student_id, relationship_type, is_active)
                VALUES (gen_random_uuid(), :parent_id, :student_id, 'parent', true)
            """),
            {"parent_id": parent_id, "student_id": student.student_id},
        )

        await session.commit()

        return {
            "parent_id": str(parent_id),
            "parent_unique_id": parent_unique_id,
            "parent_email": parent_email,
            "student_unique_id": student_unique_id,
            "status": "registered",
            "message": f"Parent account created successfully with ID {parent_unique_id}",
        }
