import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.admin import Admin
from app.services.admin_bootstrap import provision_admin


class AdminBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Admin.__table__.create(self.engine)
        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_provisions_and_updates_admin_password(self):
        first_password = "safe-admin-password-2026!"
        second_password = "another-safe-password-2026!"

        provision_admin(self.db, " admin ", first_password)
        admin = self.db.query(Admin).filter(Admin.username == "admin").one()
        self.assertTrue(verify_password(first_password, admin.password_hash))

        provision_admin(self.db, "admin", second_password)
        self.db.refresh(admin)
        self.assertTrue(verify_password(second_password, admin.password_hash))
        self.assertEqual(self.db.query(Admin).count(), 1)

    def test_rejects_short_admin_password(self):
        with self.assertRaises(ValueError):
            provision_admin(self.db, "admin", "admin")


if __name__ == "__main__":
    unittest.main()
