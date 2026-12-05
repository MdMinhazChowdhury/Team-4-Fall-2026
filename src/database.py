import sqlite3
import hashlib
import json
import os
import secrets
from pathlib import Path

try:
    from .models import Movie, Showtime, Booking
except ImportError:
    from models import Movie, Showtime, Booking


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "cinema.db"
ADMIN_SETUP_ENV_VAR = "CINEMA_ADMIN_SETUP_PASSWORD"


class CinemaDatabase:
    def __init__(self, database_path=DEFAULT_DATABASE_PATH):
        self.database_path = str(database_path)

    def connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _hash_password(password, salt=None):
        if not isinstance(password, str) or not password:
            raise ValueError("Password is required.")

        if salt is None:
            salt = secrets.token_hex(16)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            100_000,
        ).hex()
        return f"{salt}${password_hash}"

    @staticmethod
    def _verify_password(password, encoded_hash):
        try:
            salt, password_hash = encoded_hash.split("$", 1)
        except (AttributeError, ValueError):
            return False

        expected_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            100_000,
        ).hex()
        return secrets.compare_digest(expected_hash, password_hash)

    def initialize(self, seed=True):
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT,
                    role TEXT NOT NULL DEFAULT 'customer'
                        CHECK (role IN ('customer', 'administrator'))
                );

                CREATE TABLE IF NOT EXISTS movies (
                    movie_id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    rating TEXT NOT NULL,
                    runtime INTEGER NOT NULL CHECK (runtime > 0)
                );

                CREATE TABLE IF NOT EXISTS showtimes (
                    showtime_id INTEGER PRIMARY KEY,
                    movie_id INTEGER NOT NULL,
                    show_date TEXT NOT NULL,
                    show_time TEXT NOT NULL,
                    available_seats INTEGER NOT NULL CHECK (available_seats >= 0),
                    FOREIGN KEY (movie_id) REFERENCES movies(movie_id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS bookings (
                    booking_id INTEGER PRIMARY KEY,
                    user_id INTEGER,
                    showtime_id INTEGER NOT NULL,
                    ticket_count INTEGER NOT NULL CHECK (ticket_count > 0),
                    total_cost REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Confirmed',
                    ticket_type TEXT NOT NULL DEFAULT 'adult',
                    seats TEXT NOT NULL DEFAULT '[]',
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (showtime_id) REFERENCES showtimes(showtime_id)
                );
                """
            )

            booking_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(bookings)")
            }
            if "ticket_type" not in booking_columns:
                connection.execute(
                    "ALTER TABLE bookings ADD COLUMN ticket_type "
                    "TEXT NOT NULL DEFAULT 'adult'"
                )
            if "seats" not in booking_columns:
                connection.execute(
                    "ALTER TABLE bookings ADD COLUMN seats "
                    "TEXT NOT NULL DEFAULT '[]'"
                )

            if seed:
                movie_count = connection.execute(
                    "SELECT COUNT(*) FROM movies"
                ).fetchone()[0]
                if movie_count == 0:
                    connection.executemany(
                        """
                        INSERT INTO movies
                            (movie_id, title, description, rating, runtime)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        [
                            (1, "Inception", "A skilled thief enters people's dreams to steal secrets and attempts an impossible mission.", "PG-13", 148),
                            (2, "Interstellar", "A team of explorers travels beyond this galaxy to discover whether mankind has a future among the stars.", "PG-13", 169),
                            (3, "The Dark Knight", "Batman faces his greatest challenge when Gotham City is threatened by the Joker.", "PG-13", 152),
                            (4, "The Matrix", "A computer hacker discovers the truth about the world behind the screen.", "R", 136),
                        ],
                    )

                    connection.executemany(
                        """
                        INSERT INTO showtimes
                            (showtime_id, movie_id, show_date, show_time, available_seats)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        [
                            (1, 1, "2026-12-03", "12:00 PM", 50),
                            (2, 1, "2026-12-03", "3:30 PM", 45),
                            (3, 1, "2026-12-03", "7:00 PM", 40),
                            (4, 2, "2026-12-03", "1:00 PM", 50),
                            (5, 2, "2026-12-03", "6:00 PM", 35),
                            (6, 3, "2026-12-03", "2:00 PM", 45),
                            (7, 3, "2026-12-03", "8:00 PM", 40),
                            (8, 4, "2026-12-03", "4:00 PM", 50),
                            (9, 4, "2026-12-03", "9:00 PM", 30),
                        ],
                    )

    def create_user(
        self,
        username,
        password,
        role="customer",
        admin_setup_password=None,
    ):
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Username is required.")
        if role not in ("customer", "administrator"):
            raise ValueError("Invalid account role.")
        if role == "administrator":
            configured_setup_password = os.environ.get(ADMIN_SETUP_ENV_VAR)
            if not configured_setup_password:
                raise ValueError(
                    "Administrator creation is not configured. Set "
                    f"{ADMIN_SETUP_ENV_VAR} before starting the app."
                )
            if (
                not isinstance(admin_setup_password, str)
                or not secrets.compare_digest(
                    admin_setup_password,
                    configured_setup_password,
                )
            ):
                raise ValueError("Incorrect administrator setup password.")

        username = username.strip()
        password_hash = self._hash_password(password)

        with self.connect() as connection:
            try:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, password_hash, role)
                    VALUES (?, ?, ?)
                    """,
                    (username, password_hash, role),
                )
            except sqlite3.IntegrityError as error:
                raise ValueError("Username is already taken.") from error

        return {
            "user_id": cursor.lastrowid,
            "username": username,
            "role": role,
        }

    def authenticate_user(self, username, password):
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Username is required.")
        if not isinstance(password, str) or not password:
            raise ValueError("Password is required.")

        username = username.strip()
        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT user_id, username, password_hash, role
                FROM users
                WHERE username = ?
                """,
                (username,),
            ).fetchone()

        if row is None or not self._verify_password(password, row["password_hash"]):
            return None

        return {
            "user_id": row["user_id"],
            "username": row["username"],
            "role": row["role"],
        }

    def get_movies(self):
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT movie_id, title, description, rating, runtime
                FROM movies
                ORDER BY movie_id
                """
            ).fetchall()

        return [
            Movie(
                row["movie_id"],
                row["title"],
                row["description"],
                row["rating"],
                row["runtime"],
            )
            for row in rows
        ]

    def get_showtimes(self, movie_id=None):
        with self.connect() as connection:
            if movie_id is None:
                rows = connection.execute(
                    """
                    SELECT s.showtime_id, s.movie_id, s.show_date,
                           s.show_time, s.available_seats,
                           m.title, m.description, m.rating, m.runtime
                    FROM showtimes s
                    JOIN movies m ON m.movie_id = s.movie_id
                    ORDER BY s.showtime_id
                    """
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT s.showtime_id, s.movie_id, s.show_date,
                           s.show_time, s.available_seats,
                           m.title, m.description, m.rating, m.runtime
                    FROM showtimes s
                    JOIN movies m ON m.movie_id = s.movie_id
                    WHERE s.movie_id = ?
                    ORDER BY s.showtime_id
                    """,
                    (movie_id,),
                ).fetchall()

            showtimes = []
            for row in rows:
                capacity, taken_seats = self._get_showtime_seat_state(
                    connection,
                    row["showtime_id"],
                    row["available_seats"],
                )
                showtimes.append(
                    Showtime(
                        row["showtime_id"],
                        Movie(
                            row["movie_id"],
                            row["title"],
                            row["description"],
                            row["rating"],
                            row["runtime"],
                        ),
                        row["show_date"],
                        row["show_time"],
                        capacity,
                        taken_seats=taken_seats,
                    )
                )

        return showtimes

    @staticmethod
    def _get_showtime_seat_state(connection, showtime_id, available_seats):
        rows = connection.execute(
            """
            SELECT ticket_count, seats
            FROM bookings
            WHERE showtime_id = ?
            ORDER BY booking_id
            """,
            (showtime_id,),
        ).fetchall()
        capacity = available_seats + sum(row["ticket_count"] for row in rows)

        try:
            recorded_seats = [
                seat
                for row in rows
                for seat in json.loads(row["seats"] or "[]")
            ]
        except (TypeError, json.JSONDecodeError) as error:
            raise ValueError("Stored seat data is invalid.") from error

        seat_state = Showtime(
            showtime_id,
            None,
            "",
            "",
            capacity,
            taken_seats=recorded_seats,
        )
        recorded_count = len(recorded_seats)
        unrecorded_count = sum(row["ticket_count"] for row in rows) - recorded_count
        if unrecorded_count < 0:
            raise ValueError("Stored seat data does not match booking counts.")
        if unrecorded_count:
            seat_state.update_seats(unrecorded_count)
        if seat_state.get_availability() != available_seats:
            raise ValueError("Stored bookings do not match showtime availability.")
        return capacity, seat_state.get_taken_seats()

    def save_booking(self, booking, user_id=None):
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            showtime_row = connection.execute(
                """
                SELECT available_seats
                FROM showtimes
                WHERE showtime_id = ?
                """,
                (booking.showtime.showtime_id,),
            ).fetchone()

            if showtime_row is None:
                raise ValueError("Showtime does not exist.")
            if showtime_row["available_seats"] < booking.ticket_count:
                raise ValueError("Not enough available seats for this showtime.")

            capacity, taken_seats = self._get_showtime_seat_state(
                connection,
                booking.showtime.showtime_id,
                showtime_row["available_seats"],
            )
            seat_state = Showtime(
                booking.showtime.showtime_id,
                booking.showtime.movie,
                booking.showtime.date,
                booking.showtime.time,
                capacity,
                taken_seats=taken_seats,
            )
            if booking.seats:
                if len(booking.seats) != booking.ticket_count:
                    raise ValueError("Number of seats must match the ticket count.")
                chosen_seats = seat_state.reserve_seat_labels(booking.seats)
            else:
                chosen_seats = seat_state.update_seats(booking.ticket_count)

            cursor = connection.execute(
                """
                INSERT INTO bookings
                    (booking_id, user_id, showtime_id, ticket_count,
                     total_cost, status, ticket_type, seats)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    booking.booking_id,
                    user_id,
                    booking.showtime.showtime_id,
                    booking.ticket_count,
                    booking.total_cost,
                    booking.status,
                    booking.ticket_type,
                    json.dumps(chosen_seats),
                ),
            )
            connection.execute(
                """
                UPDATE showtimes
                SET available_seats = available_seats - ?
                WHERE showtime_id = ?
                """,
                (booking.ticket_count, booking.showtime.showtime_id),
            )

        booking.seats = chosen_seats
        return cursor.lastrowid

    def get_user_bookings(self, user_id):
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT b.booking_id, b.ticket_count, b.total_cost, b.status,
                       b.ticket_type, b.seats,
                       s.showtime_id, s.show_date, s.show_time, s.available_seats,
                       m.movie_id, m.title, m.description, m.rating, m.runtime
                FROM bookings b
                JOIN showtimes s ON s.showtime_id = b.showtime_id
                JOIN movies m ON m.movie_id = s.movie_id
                WHERE b.user_id = ?
                ORDER BY b.booking_id
                """,
                (user_id,),
            ).fetchall()

            bookings = []
            for row in rows:
                capacity, taken_seats = self._get_showtime_seat_state(
                    connection,
                    row["showtime_id"],
                    row["available_seats"],
                )
                showtime = Showtime(
                    row["showtime_id"],
                    Movie(
                        row["movie_id"],
                        row["title"],
                        row["description"],
                        row["rating"],
                        row["runtime"],
                    ),
                    row["show_date"],
                    row["show_time"],
                    capacity,
                    taken_seats=taken_seats,
                )
                bookings.append(
                    Booking(
                        row["booking_id"],
                        user_id,
                        showtime,
                        row["ticket_count"],
                        row["ticket_type"],
                        json.loads(row["seats"] or "[]"),
                        total_cost=row["total_cost"],
                    )
                )

        return bookings

    def get_next_booking_id(self):
        with self.connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(MAX(booking_id), 0) + 1 FROM bookings"
            ).fetchone()
        return row[0]

    def _require_administrator(self, user_id):
        with self.connect() as connection:
            row = connection.execute(
                "SELECT role FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()

        if row is None or row["role"] != "administrator":
            raise PermissionError("Administrator access required.")

    def add_movie(self, administrator_id, title, description, rating, runtime):
        self._require_administrator(administrator_id)
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Movie title is required.")
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Movie description is required.")
        if not isinstance(rating, str) or not rating.strip():
            raise ValueError("Movie rating is required.")
        if isinstance(runtime, bool) or not isinstance(runtime, int) or runtime <= 0:
            raise ValueError("Movie runtime must be a positive integer.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO movies (title, description, rating, runtime)
                VALUES (?, ?, ?, ?)
                """,
                (title.strip(), description.strip(), rating.strip(), runtime),
            )
        return cursor.lastrowid

    def update_movie(self, administrator_id, movie_id, title, description, rating, runtime):
        self._require_administrator(administrator_id)
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Movie title is required.")
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Movie description is required.")
        if not isinstance(rating, str) or not rating.strip():
            raise ValueError("Movie rating is required.")
        if isinstance(runtime, bool) or not isinstance(runtime, int) or runtime <= 0:
            raise ValueError("Movie runtime must be a positive integer.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE movies
                SET title = ?, description = ?, rating = ?, runtime = ?
                WHERE movie_id = ?
                """,
                (
                    title.strip(),
                    description.strip(),
                    rating.strip(),
                    runtime,
                    movie_id,
                ),
            )

        if cursor.rowcount == 0:
            raise ValueError("Movie does not exist.")

    def delete_movie(self, administrator_id, movie_id):
        self._require_administrator(administrator_id)

        with self.connect() as connection:
            booking_count = connection.execute(
                """
                SELECT COUNT(*)
                FROM bookings b
                JOIN showtimes s ON s.showtime_id = b.showtime_id
                WHERE s.movie_id = ?
                """,
                (movie_id,),
            ).fetchone()[0]
            if booking_count:
                raise ValueError("Cannot delete a movie that has bookings.")

            cursor = connection.execute(
                "DELETE FROM movies WHERE movie_id = ?",
                (movie_id,),
            )

        if cursor.rowcount == 0:
            raise ValueError("Movie does not exist.")

    def add_showtime(self, administrator_id, movie_id, show_date, show_time, available_seats):
        self._require_administrator(administrator_id)
        if not isinstance(show_date, str) or not show_date.strip():
            raise ValueError("Show date is required.")
        if not isinstance(show_time, str) or not show_time.strip():
            raise ValueError("Show time is required.")
        if (
            isinstance(available_seats, bool)
            or not isinstance(available_seats, int)
            or available_seats < 0
        ):
            raise ValueError("Available seats must be a non-negative integer.")

        with self.connect() as connection:
            movie_row = connection.execute(
                "SELECT movie_id FROM movies WHERE movie_id = ?",
                (movie_id,),
            ).fetchone()
            if movie_row is None:
                raise ValueError("Movie does not exist.")

            cursor = connection.execute(
                """
                INSERT INTO showtimes
                    (movie_id, show_date, show_time, available_seats)
                VALUES (?, ?, ?, ?)
                """,
                (
                    movie_id,
                    show_date.strip(),
                    show_time.strip(),
                    available_seats,
                ),
            )
        return cursor.lastrowid

    def update_showtime(
        self,
        administrator_id,
        showtime_id,
        movie_id,
        show_date,
        show_time,
        available_seats,
    ):
        self._require_administrator(administrator_id)
        if not isinstance(show_date, str) or not show_date.strip():
            raise ValueError("Show date is required.")
        if not isinstance(show_time, str) or not show_time.strip():
            raise ValueError("Show time is required.")
        if (
            isinstance(available_seats, bool)
            or not isinstance(available_seats, int)
            or available_seats < 0
        ):
            raise ValueError("Available seats must be a non-negative integer.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE showtimes
                SET movie_id = ?, show_date = ?, show_time = ?, available_seats = ?
                WHERE showtime_id = ?
                """,
                (
                    movie_id,
                    show_date.strip(),
                    show_time.strip(),
                    available_seats,
                    showtime_id,
                ),
            )

        if cursor.rowcount == 0:
            raise ValueError("Showtime does not exist.")

    def delete_showtime(self, administrator_id, showtime_id):
        self._require_administrator(administrator_id)

        with self.connect() as connection:
            booking_count = connection.execute(
                "SELECT COUNT(*) FROM bookings WHERE showtime_id = ?",
                (showtime_id,),
            ).fetchone()[0]
            if booking_count:
                raise ValueError("Cannot delete a showtime that has bookings.")

            cursor = connection.execute(
                "DELETE FROM showtimes WHERE showtime_id = ?",
                (showtime_id,),
            )

        if cursor.rowcount == 0:
            raise ValueError("Showtime does not exist.")

    def get_users(self, administrator_id):
        self._require_administrator(administrator_id)
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT user_id, username, role
                FROM users
                ORDER BY user_id
                """
            ).fetchall()

        return [
            {
                "user_id": row["user_id"],
                "username": row["username"],
                "role": row["role"],
            }
            for row in rows
        ]

    def get_all_bookings(self, administrator_id):
        self._require_administrator(administrator_id)

        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT b.booking_id, b.user_id, u.username,
                       b.showtime_id, m.title AS movie_title,
                       s.show_date, s.show_time, b.ticket_count,
                       b.total_cost, b.status, b.ticket_type, b.seats
                FROM bookings b
                LEFT JOIN users u ON u.user_id = b.user_id
                JOIN showtimes s ON s.showtime_id = b.showtime_id
                JOIN movies m ON m.movie_id = s.movie_id
                ORDER BY b.booking_id
                """
            ).fetchall()

        return [
            {
                "booking_id": row["booking_id"],
                "user_id": row["user_id"],
                "username": row["username"],
                "showtime_id": row["showtime_id"],
                "movie_title": row["movie_title"],
                "show_date": row["show_date"],
                "show_time": row["show_time"],
                "ticket_count": row["ticket_count"],
                "total_cost": row["total_cost"],
                "status": row["status"],
                "ticket_type": row["ticket_type"],
                "seats": json.loads(row["seats"] or "[]"),
            }
            for row in rows
        ]

    def create_managed_user(
        self,
        administrator_id,
        username,
        password,
        role="customer",
        admin_setup_password=None,
    ):
        self._require_administrator(administrator_id)
        return self.create_user(
            username,
            password,
            role,
            admin_setup_password=admin_setup_password,
        )

    def delete_user(self, administrator_id, user_id):
        self._require_administrator(administrator_id)

        if administrator_id == user_id:
            raise ValueError("You cannot delete the account that is currently logged in.")

        with self.connect() as connection:
            account_row = connection.execute(
                "SELECT role FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if account_row is None:
                raise ValueError("Account does not exist.")

            if account_row["role"] == "administrator":
                administrator_count = connection.execute(
                    """
                    SELECT COUNT(*)
                    FROM users
                    WHERE role = 'administrator'
                    """
                ).fetchone()[0]
                if administrator_count <= 1:
                    raise ValueError("Cannot delete the last administrator account.")

            connection.execute(
                "UPDATE bookings SET user_id = NULL WHERE user_id = ?",
                (user_id,),
            )
            connection.execute(
                "DELETE FROM users WHERE user_id = ?",
                (user_id,),
            )
