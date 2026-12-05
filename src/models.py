import re


def _row_name(row_index: int) -> str:
    name = ""
    number = row_index + 1
    while number > 0:
        number, remainder = divmod(number - 1, 26)
        name = chr(65 + remainder) + name
    return name


class Movie:
    def __init__(self, movie_id: int, title: str, description: str, rating: str, runtime: int):
        self.movie_id = movie_id
        self.title = title
        self.description = description
        self.rating = rating
        self.runtime = runtime

    def get_movie_info(self) -> str:
        return f"{self.title} ({self.rating}) - {self.runtime} mins"


class Showtime:
    def __init__(
        self,
        showtime_id: int,
        movie: Movie,
        date: str,
        time: str,
        available_seats: int,
        seats_per_row: int = 10,
        taken_seats=None,
    ):
        if (
            isinstance(available_seats, bool)
            or not isinstance(available_seats, int)
            or available_seats < 0
        ):
            raise ValueError("Available seats must be a non-negative integer.")
        if (
            isinstance(seats_per_row, bool)
            or not isinstance(seats_per_row, int)
            or seats_per_row < 1
        ):
            raise ValueError("Seats per row must be a positive integer.")

        self.showtime_id = showtime_id
        self.movie = movie
        self.date = date
        self.time = time
        self.total_seats = available_seats
        self.seats_per_row = seats_per_row
        self._taken = set()
        self._scan_from = 0

        if taken_seats:
            self.reserve_seat_labels(taken_seats)

    @property
    def available_seats(self) -> int:
        return self.total_seats - len(self._taken)

    def _index(self, label) -> int:
        match = (
            re.fullmatch(r"([A-Z]+)(\d+)", label.strip().upper())
            if isinstance(label, str)
            else None
        )
        if match is None:
            raise ValueError(f"Seat {label} is not a valid seat name.")

        row = 0
        for letter in match.group(1):
            row = row * 26 + ord(letter) - ord("A") + 1
        row -= 1
        column = int(match.group(2))
        index = row * self.seats_per_row + column - 1
        if column < 1 or column > self.seats_per_row or index >= self.total_seats:
            raise ValueError(f"Seat {label} does not exist in this showtime.")
        return index

    def _label(self, index: int) -> str:
        row, column = divmod(index, self.seats_per_row)
        return f"{_row_name(row)}{column + 1}"

    def get_availability(self) -> int:
        return self.available_seats

    def update_seats(self, count: int):
        if (
            isinstance(count, bool)
            or not isinstance(count, int)
            or count < 0
            or count > self.available_seats
        ):
            raise ValueError("Invalid seat count for showtime.")

        assigned = []
        index = self._scan_from
        while len(assigned) < count:
            if index not in self._taken:
                self._taken.add(index)
                assigned.append(self._label(index))
            index += 1
        self._scan_from = index
        return assigned

    def reserve_seat_labels(self, labels):
        if not isinstance(labels, (list, tuple)) or not labels:
            raise ValueError("Choose at least one seat.")

        indexes = [self._index(label) for label in labels]
        if len(set(indexes)) != len(indexes):
            raise ValueError("A seat was listed twice.")
        for index in indexes:
            if index in self._taken:
                raise ValueError(f"Seat {self._label(index)} is already taken.")

        self._taken.update(indexes)
        return [self._label(index) for index in indexes]

    def release_seats(self, labels):
        if not labels:
            return
        indexes = [self._index(label) for label in labels]
        if len(set(indexes)) != len(indexes):
            raise ValueError("A seat was listed twice.")
        for index in indexes:
            if index not in self._taken:
                raise ValueError(f"Seat {self._label(index)} is not currently taken.")

        for index in indexes:
            self._taken.remove(index)
        self._scan_from = min(self._scan_from, *indexes)

    def is_seat_taken(self, label) -> bool:
        return self._index(label) in self._taken

    def get_taken_seats(self):
        return [self._label(index) for index in sorted(self._taken)]

    def get_free_seats(self):
        return [
            self._label(index)
            for index in range(self.total_seats)
            if index not in self._taken
        ]

    def get_seat_map(self):
        rows = []
        for start in range(0, self.total_seats, self.seats_per_row):
            end = min(start + self.seats_per_row, self.total_seats)
            rows.append(
                [
                    {"seat": self._label(index), "taken": index in self._taken}
                    for index in range(start, end)
                ]
            )
        return rows


class Booking:
    def __init__(
        self,
        booking_id: int,
        customer_id: int,
        showtime: Showtime,
        ticket_count: int,
        ticket_type: str = "adult",
        seats=None,
        total_cost=None,
    ):
        try:
            from .factories import PricingFactory
        except ImportError:
            from factories import PricingFactory

        self.booking_id = booking_id
        self.customer_id = customer_id
        self.showtime = showtime
        self.ticket_count = ticket_count
        if total_cost is None:
            self.ticket_type = PricingFactory.normalize_type(ticket_type)
        elif isinstance(ticket_type, str) and ticket_type.strip():
            self.ticket_type = ticket_type.strip().lower()
        else:
            raise ValueError("Ticket type cannot be empty.")
        if seats is not None and not isinstance(seats, (list, tuple)):
            raise ValueError("Seats must be provided as a list or tuple.")
        self.seats = list(seats) if seats else []
        if self.seats and len(self.seats) != ticket_count:
            raise ValueError("Number of seats must match the ticket count.")
        self._stored_total_cost = total_cost
        self.total_cost = self.calculate_cost()
        self.status = "Confirmed"

    def calculate_cost(self) -> float:
        if self._stored_total_cost is not None:
            return self._stored_total_cost

        try:
            from .factories import PricingFactory
        except ImportError:
            from factories import PricingFactory

        return self.ticket_count * PricingFactory.get_price(self.ticket_type)

    def get_confirmation(self) -> str:
        return f"Booking #{self.booking_id}: {self.ticket_count} ticket(s) for {self.showtime.movie.title} on {self.showtime.date} at {self.showtime.time}."
