import json
import os
from django.conf import settings
from django.test import TestCase
from planner.services.user_service import UserManager
from planner.services.team_service import TeamManager
from planner.services.board_service import ProjectBoardManager


class PlannerEndToEndTests(TestCase):
    def setUp(self):
        self.user_mgr = UserManager()
        self.team_mgr = TeamManager()
        self.board_mgr = ProjectBoardManager()

    def _create_user(self, name="alice", display_name="Alice"):
        res = json.loads(
            self.user_mgr.create_user(json.dumps({"name": name, "display_name": display_name}))
        )
        return res["id"]

    def _create_team(self, admin_id, name="Core", description="Core engineering"):
        res = json.loads(
            self.team_mgr.create_team(
                json.dumps({"name": name, "description": description, "admin": admin_id})
            )
        )
        return res["id"]

    def test_user_lifecycle_and_constraints(self):
        uid = self._create_user("mohit", "Mohit Gupta")

        # Duplicate name fails
        with self.assertRaises(ValueError):
            self._create_user("mohit", "Duplicate")

        # Max length > 64 fails
        with self.assertRaises(ValueError):
            self._create_user("a" * 65, "Too Long")

        # Describe & list
        desc = json.loads(self.user_mgr.describe_user(json.dumps({"id": uid})))
        self.assertEqual(desc["name"], "mohit")
        self.assertEqual(desc["description"], "Mohit Gupta")

        users = json.loads(self.user_mgr.list_users())
        self.assertEqual(len(users), 1)

        # Updating username fails
        with self.assertRaises(ValueError):
            self.user_mgr.update_user(
                json.dumps({"id": uid, "user": {"name": "other", "display_name": "New"}})
            )

        # Updating display_name succeeds (up to 128 chars)
        self.user_mgr.update_user(
            json.dumps({"id": uid, "user": {"name": "mohit", "display_name": "M" * 100}})
        )
        updated = json.loads(self.user_mgr.describe_user(json.dumps({"id": uid})))
        self.assertEqual(updated["description"], "M" * 100)

    def test_team_lifecycle_and_50_user_cap(self):
        admin_id = self._create_user("admin", "Admin")
        u2 = self._create_user("bob", "Bob")
        tid = self._create_team(admin_id, "Backend", "API Team")

        # Add user
        self.team_mgr.add_users_to_team(json.dumps({"id": tid, "users": [u2]}))
        members = json.loads(self.team_mgr.list_team_users(json.dumps({"id": tid})))
        self.assertEqual(len(members), 2)

        # User's teams
        user_teams = json.loads(self.user_mgr.get_user_teams(json.dumps({"id": u2})))
        self.assertEqual(len(user_teams), 1)
        self.assertEqual(user_teams[0]["name"], "Backend")

        # Cannot remove admin
        with self.assertRaises(ValueError):
            self.team_mgr.remove_users_from_team(json.dumps({"id": tid, "users": [admin_id]}))

        # Remove regular user
        self.team_mgr.remove_users_from_team(json.dumps({"id": tid, "users": [u2]}))
        members = json.loads(self.team_mgr.list_team_users(json.dumps({"id": tid})))
        self.assertEqual(len(members), 1)

        # 50 user cap
        extra_ids = [self._create_user(f"u{i}", f"User {i}") for i in range(50)]
        with self.assertRaises(ValueError):
            self.team_mgr.add_users_to_team(json.dumps({"id": tid, "users": extra_ids}))

    def test_board_tasks_close_and_export(self):
        uid = self._create_user("dev1", "Dev One")
        tid = self._create_team(uid, "Alpha", "Alpha Team")

        bid = json.loads(
            self.board_mgr.create_board(
                json.dumps({"name": "Sprint 1", "description": "Initial sprint", "team_id": tid})
            )
        )["id"]

        # Duplicate board name in same team fails
        with self.assertRaises(ValueError):
            self.board_mgr.create_board(
                json.dumps({"name": "Sprint 1", "description": "Dup", "team_id": tid})
            )

        # Add task
        task_id = json.loads(
            self.board_mgr.add_task(
                json.dumps(
                    {
                        "title": "Setup Django",
                        "description": "Configure models and services",
                        "user_id": uid,
                        "board_id": bid,
                    }
                )
            )
        )["id"]

        # Closing with OPEN task fails
        with self.assertRaises(ValueError):
            self.board_mgr.close_board(json.dumps({"id": bid}))

        # Export board and verify file created
        export_res = json.loads(self.board_mgr.export_board(json.dumps({"id": bid})))
        out_path = os.path.join(settings.OUT_DIR, export_res["out_file"])
        self.assertTrue(os.path.exists(out_path))
        os.remove(out_path)  # clean up test artifact

        # Complete task & close board
        self.board_mgr.update_task_status(json.dumps({"id": task_id, "status": "COMPLETE"}))
        self.board_mgr.close_board(json.dumps({"id": bid}))

        # Closed board should not appear in list_boards
        open_boards = json.loads(self.board_mgr.list_boards(json.dumps({"id": tid})))
        self.assertEqual(len(open_boards), 0)

        # Cannot add task to CLOSED board
        with self.assertRaises(ValueError):
            self.board_mgr.add_task(
                json.dumps(
                    {
                        "title": "Late Task",
                        "description": "Should fail",
                        "user_id": uid,
                        "board_id": bid,
                    }
                )
            )