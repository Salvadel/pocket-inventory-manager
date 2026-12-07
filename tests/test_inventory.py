import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import auth
import database
import inventory
import security


class PocketInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_db = database.DB_NAME
        database.DB_NAME = Path(self.tmp.name) / "inventory.db"
        inventory.startup()

    def tearDown(self):
        database.DB_NAME = self.orig_db
        self.tmp.cleanup()

    def test_default_user_and_backup_reset(self):
        created, _ = inventory.create_default_user("Admin", "ChangeMe123!")
        self.assertTrue(created)
        ok, _ = auth.login_user("Admin", "ChangeMe123!")
        self.assertTrue(ok)
        self.assertTrue(auth.check_user_needs_backup("Admin"))

        ok_set, _ = auth.setup_backup_code("Admin", "Backup123!")
        self.assertTrue(ok_set)
        self.assertFalse(auth.check_user_needs_backup("Admin"))

        ok_reset, _ = auth.reset_password_with_backup("Admin", "Backup123!", "NewPass456!")
        self.assertTrue(ok_reset)
        self.assertTrue(auth.login_user("Admin", "NewPass456!")[0])
        self.assertFalse(auth.login_user("Admin", "ChangeMe123!")[0])

    def test_inventory_crud_categories_and_vendors(self):
        inventory.add_inventory_item(
            "Carbon Sheet",
            10,
            date_added="2026-01-01",
            date_expired="2027-01-01",
            location="Shelf A",
            category="Composites",
            vendor="Acme",
        )
        items, err = inventory.view_inventory()
        self.assertIsNone(err)
        self.assertEqual(len(items), 1)
        item_id = items[0][0]

        matches = inventory.search_inventory("Carbon")
        self.assertEqual(len(matches), 1)

        inventory.new_category("Lab Supplies")
        inventory.assign_item_to_category(item_id, "Lab Supplies")
        self.assertEqual(len(inventory.get_all_items_by_category("Lab Supplies")), 1)

        inventory.add_item_to_buy_list(item_id, 5)
        self.assertEqual(len(inventory.view_to_buy_list()), 1)

        inventory.remove_item_from_to_buy_list(item_id)
        inventory.remove_inventory_item(item_id)
        items_after, _ = inventory.view_inventory()
        self.assertIsNone(items_after)

    def test_security_validators(self):
        self.assertFalse(security.validate_password("weak")[0])
        self.assertTrue(security.validate_password("StrongPass1!")[0])
        with self.assertRaises(ValueError):
            security.validate_quantity(-1)
        with self.assertRaises(ValueError):
            security.validate_date("01-01-2026")
        with self.assertRaises(ValueError):
            security.validate_filename("bad/name")


if __name__ == "__main__":
    unittest.main()
