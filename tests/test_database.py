import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from src.database import CinemaDatabase


class TestCinemaDatabase(unittest.TestCase):
    ADMIN_SETUP_PASSWORD = "test-setup-password"

    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = os.path.join(
            temporary_directory.name, "test-cinema.db"
        )
        self.database = CinemaDatabase(self.database_path)
        self.database.initialize(seed=True)

    def create_administrator(self, username="admin"):
        with patch.dict(
            os.environ,
            {"CINEMA_ADMIN_SETUP_PASSWORD": self.ADMIN_SETUP_PASSWORD},
        ):
            return self.database.create_user(
                username,
                "password",
                role="administrator",
                admin_setup_password=self.ADMIN_SETUP_PASSWORD,
            )

    def test_initialize_creates_tables_and_seed_data(self):
        movies = self.database.get_movies()
        showtimes = self.database.get_showtimes()

        self.assertEqual(len(movies), 4)
        self.assertEqual(len(showtimes), 9)

        with sqlite3.connect(self.database_path) as connection:
            table_names = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }

        self.assertTrue(
            {"users", "movies", "showtimes", "bookings"}.issubset(table_names)
        )

    def test_initialize_with_seed_false_has_no_seed_data(self):
        empty_database_path = os.path.join(
            os.path.dirname(self.database_path), "empty.db"
        )
        database = CinemaDatabase(empty_database_path)
        database.initialize(seed=False)

        self.assertEqual(database.get_movies(), [])
        self.assertEqual(database.get_showtimes(), [])

    def test_initialize_migrates_existing_bookings_table(self):
        legacy_path = os.path.join(
            os.path.dirname(self.database_path), "legacy-cinema.db"
        )
        with sqlite3.connect(legacy_path) as connection:
            connection.execute(
                """
                CREATE TABLE bookings (
                    booking_id INTEGER PRIMARY KEY,
                    user_id INTEGER,
                    showtime_id INTEGER NOT NULL,
                    ticket_count INTEGER NOT NULL,
                    total_cost REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Confirmed'
                )
                """
            )

        CinemaDatabase(legacy_path).initialize(seed=False)
        with sqlite3.connect(legacy_path) as connection:
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(bookings)")
            }

        self.assertTrue({"ticket_type", "seats"}.issubset(columns))

    def test_get_showtimes_can_filter_by_movie(self):
        inception_showtimes = self.database.get_showtimes(movie_id=1)

        self.assertEqual(len(inception_showtimes), 3)
        self.assertTrue(
            all(showtime.movie.movie_id == 1 for showtime in inception_showtimes)
        )

    def test_save_booking_updates_seats_and_persists_booking(self):
        showtimes = self.database.get_showtimes(movie_id=1)
        showtime = showtimes[0]

        from src.models import Booking

        booking = Booking(1, 1, showtime, 2)
        self.database.save_booking(booking)

        with sqlite3.connect(self.database_path) as connection:
            booking_row = connection.execute(
                "SELECT ticket_count, total_cost, status FROM bookings"
            ).fetchone()
            remaining_seats = connection.execute(
                "SELECT available_seats FROM showtimes WHERE showtime_id = 1"
            ).fetchone()[0]

        self.assertEqual(booking_row, (2, 25.0, "Confirmed"))
        self.assertEqual(remaining_seats, 48)

    def test_ticket_type_and_seats_persist_and_reload(self):
        from src.factories import BookingFactory

        user = self.database.create_user("seat-customer", "password")
        showtime = self.database.get_showtimes(movie_id=1)[0]
        booking = BookingFactory.create_booking(
            501,
            user["user_id"],
            showtime,
            2,
            ticket_type="child",
            seats=["A5", "A6"],
        )
        self.database.save_booking(booking, user["user_id"])

        reloaded_showtime = self.database.get_showtimes(movie_id=1)[0]
        reloaded_booking = self.database.get_user_bookings(user["user_id"])[0]

        self.assertEqual(booking.total_cost, 16.0)
        self.assertTrue(reloaded_showtime.is_seat_taken("A5"))
        self.assertTrue(reloaded_showtime.is_seat_taken("A6"))
        self.assertEqual(reloaded_booking.ticket_type, "child")
        self.assertEqual(reloaded_booking.seats, ["A5", "A6"])
        self.assertEqual(reloaded_booking.total_cost, 16.0)

    def test_save_booking_rejects_overbooking_without_changing_seats(self):
        showtime = self.database.get_showtimes(movie_id=1)[0]

        from src.models import Booking

        booking = Booking(1, 1, showtime, 51)

        with self.assertRaises(ValueError):
            self.database.save_booking(booking)

        unchanged_showtime = self.database.get_showtimes(movie_id=1)[0]
        self.assertEqual(unchanged_showtime.available_seats, 50)

    def test_create_user_hashes_password_and_authenticates(self):
        user = self.database.create_user("customer1", "secure-password")

        self.assertEqual(user["username"], "customer1")
        self.assertEqual(user["role"], "customer")
        self.assertIsNotNone(
            self.database.authenticate_user("customer1", "secure-password")
        )

        with sqlite3.connect(self.database_path) as connection:
            stored_hash = connection.execute(
                "SELECT password_hash FROM users WHERE username = ?",
                ("customer1",),
            ).fetchone()[0]

        self.assertNotEqual(stored_hash, "secure-password")

    def test_authenticate_user_rejects_wrong_password(self):
        self.database.create_user("customer1", "secure-password")

        self.assertIsNone(
            self.database.authenticate_user("customer1", "wrong-password")
        )

    def test_create_user_rejects_duplicate_username(self):
        self.database.create_user("customer1", "secure-password")

        with self.assertRaisesRegex(ValueError, "already taken"):
            self.database.create_user("customer1", "another-password")

    def test_create_user_rejects_empty_credentials_and_invalid_role(self):
        with self.assertRaises(ValueError):
            self.database.create_user("", "secure-password")
        with self.assertRaises(ValueError):
            self.database.create_user("customer1", "")
        with self.assertRaises(ValueError):
            self.database.create_user("customer1", "secure-password", "owner")

    def test_admin_creation_requires_configured_setup_password(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "not configured"):
                self.database.create_user(
                    "admin",
                    "account-password",
                    role="administrator",
                    admin_setup_password=self.ADMIN_SETUP_PASSWORD,
                )

    def test_admin_creation_rejects_incorrect_setup_password(self):
        with patch.dict(
            os.environ,
            {"CINEMA_ADMIN_SETUP_PASSWORD": self.ADMIN_SETUP_PASSWORD},
        ):
            with self.assertRaisesRegex(ValueError, "Incorrect"):
                self.database.create_user(
                    "admin",
                    "account-password",
                    role="administrator",
                    admin_setup_password="wrong-setup-password",
                )

    def test_admin_creation_accepts_correct_setup_password(self):
        with patch.dict(
            os.environ,
            {"CINEMA_ADMIN_SETUP_PASSWORD": self.ADMIN_SETUP_PASSWORD},
        ):
            administrator = self.database.create_user(
                "admin",
                "account-password",
                role="administrator",
                admin_setup_password=self.ADMIN_SETUP_PASSWORD,
            )

        self.assertEqual(administrator["role"], "administrator")

    def test_get_user_bookings_filters_by_user(self):
        first_user = self.database.create_user("first", "password")
        second_user = self.database.create_user("second", "password")
        showtime = self.database.get_showtimes(movie_id=1)[0]

        from src.models import Booking

        first_booking = Booking(101, first_user["user_id"], showtime, 2)
        self.database.save_booking(first_booking, first_user["user_id"])

        second_booking = Booking(102, second_user["user_id"], showtime, 1)
        self.database.save_booking(second_booking, second_user["user_id"])

        first_bookings = self.database.get_user_bookings(first_user["user_id"])
        second_bookings = self.database.get_user_bookings(second_user["user_id"])

        self.assertEqual(len(first_bookings), 1)
        self.assertEqual(first_bookings[0].booking_id, 101)
        self.assertEqual(len(second_bookings), 1)
        self.assertEqual(second_bookings[0].booking_id, 102)

    def test_administrator_can_add_update_and_delete_movie(self):
        administrator = self.create_administrator()

        movie_id = self.database.add_movie(
            administrator["user_id"],
            "New Movie",
            "A test movie.",
            "PG",
            100,
        )
        self.database.update_movie(
            administrator["user_id"],
            movie_id,
            "Updated Movie",
            "Updated description.",
            "PG-13",
            110,
        )

        updated_movie = next(
            movie
            for movie in self.database.get_movies()
            if movie.movie_id == movie_id
        )
        self.assertEqual(updated_movie.title, "Updated Movie")
        self.assertEqual(updated_movie.runtime, 110)

        self.database.delete_movie(administrator["user_id"], movie_id)
        self.assertFalse(
            any(
                movie.movie_id == movie_id
                for movie in self.database.get_movies()
            )
        )

    def test_customer_cannot_manage_movies(self):
        customer = self.database.create_user("customer", "password")

        with self.assertRaises(PermissionError):
            self.database.add_movie(
                customer["user_id"],
                "Not Allowed",
                "Description",
                "PG",
                90,
            )

    def test_administrator_can_add_update_and_delete_showtime(self):
        administrator = self.create_administrator()
        showtime_id = self.database.add_showtime(
            administrator["user_id"],
            1,
            "2026-12-10",
            "10:30 AM",
            25,
        )
        self.database.update_showtime(
            administrator["user_id"],
            showtime_id,
            1,
            "2026-12-11",
            "11:30 AM",
            20,
        )

        showtime = next(
            showtime
            for showtime in self.database.get_showtimes(movie_id=1)
            if showtime.showtime_id == showtime_id
        )
        self.assertEqual(showtime.date, "2026-12-11")
        self.assertEqual(showtime.time, "11:30 AM")
        self.assertEqual(showtime.available_seats, 20)

        self.database.delete_showtime(administrator["user_id"], showtime_id)
        self.assertFalse(
            any(
                showtime.showtime_id == showtime_id
                for showtime in self.database.get_showtimes(movie_id=1)
            )
        )

    def test_delete_movie_or_showtime_rejects_existing_bookings(self):
        administrator = self.create_administrator()
        customer = self.database.create_user("customer", "password")
        showtime = self.database.get_showtimes(movie_id=1)[0]

        from src.models import Booking

        booking = Booking(201, customer["user_id"], showtime, 2)
        self.database.save_booking(booking, customer["user_id"])

        with self.assertRaisesRegex(ValueError, "bookings"):
            self.database.delete_showtime(
                administrator["user_id"],
                showtime.showtime_id,
            )
        with self.assertRaisesRegex(ValueError, "bookings"):
            self.database.delete_movie(
                administrator["user_id"],
                1,
            )

    def test_administrator_can_create_customer_and_administrator_accounts(self):
        administrator = self.create_administrator()

        customer = self.database.create_managed_user(
            administrator["user_id"],
            "customer2",
            "password",
            "customer",
        )
        with patch.dict(
            os.environ,
            {"CINEMA_ADMIN_SETUP_PASSWORD": self.ADMIN_SETUP_PASSWORD},
        ):
            other_admin = self.database.create_managed_user(
                administrator["user_id"],
                "admin2",
                "password",
                "administrator",
                admin_setup_password=self.ADMIN_SETUP_PASSWORD,
            )

        users = self.database.get_users(administrator["user_id"])
        self.assertTrue(
            any(
                user["username"] == customer["username"]
                and user["role"] == "customer"
                for user in users
            )
        )
        self.assertTrue(
            any(
                user["username"] == other_admin["username"]
                and user["role"] == "administrator"
                for user in users
            )
        )

    def test_administrator_can_view_all_bookings_without_password_data(self):
        administrator = self.create_administrator()
        customer = self.database.create_user("customer", "password")
        showtime = self.database.get_showtimes(movie_id=1)[0]

        from src.models import Booking

        booking = Booking(301, customer["user_id"], showtime, 2)
        self.database.save_booking(booking, customer["user_id"])

        all_bookings = self.database.get_all_bookings(
            administrator["user_id"]
        )

        self.assertEqual(len(all_bookings), 1)
        self.assertEqual(all_bookings[0]["username"], "customer")
        self.assertEqual(all_bookings[0]["movie_title"], "Inception")
        self.assertEqual(all_bookings[0]["ticket_count"], 2)
        self.assertEqual(all_bookings[0]["total_cost"], 25.0)
        self.assertNotIn("password_hash", all_bookings[0])

    def test_customer_cannot_view_all_bookings(self):
        customer = self.database.create_user("customer", "password")

        with self.assertRaises(PermissionError):
            self.database.get_all_bookings(customer["user_id"])

    def test_customer_cannot_manage_accounts(self):
        customer = self.database.create_user("customer", "password")

        with self.assertRaises(PermissionError):
            self.database.get_users(customer["user_id"])
        with self.assertRaises(PermissionError):
            self.database.create_managed_user(
                customer["user_id"],
                "customer2",
                "password",
            )

    def test_administrator_cannot_delete_self_or_last_administrator(self):
        administrator = self.create_administrator()

        with self.assertRaisesRegex(ValueError, "currently logged in"):
            self.database.delete_user(
                administrator["user_id"],
                administrator["user_id"],
            )

    def test_administrator_can_delete_another_account(self):
        administrator = self.create_administrator()
        customer = self.database.create_managed_user(
            administrator["user_id"],
            "customer2",
            "password",
        )

        self.database.delete_user(
            administrator["user_id"],
            customer["user_id"],
        )

        usernames = {
            user["username"]
            for user in self.database.get_users(administrator["user_id"])
        }
        self.assertNotIn("customer2", usernames)


if __name__ == "__main__":
    unittest.main()
