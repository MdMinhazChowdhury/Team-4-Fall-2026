# src/models.py
#(P:B) re is used to read seat names like A1 and B12
import re

#(P:B) turns a row number into a row name, 0 is A, 25 is Z, 26 is AA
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
    def __init__(self, showtime_id: int, movie: Movie, date: str, time: str, available_seats: int, seats_per_row: int = 10):

        self.showtime_id = showtime_id
        self.movie = movie
        self.date = date
        self.time = time

       
        if isinstance(seats_per_row, bool) or not isinstance(seats_per_row, int) or seats_per_row < 1:
            raise ValueError("Seats per row must be a positive integer.")
        self.seats_per_row = seats_per_row
        self.total_seats = available_seats
        self._taken = set()  # Set to keep track of taken seat labels
        self._scan_from = 0  # Row index to start scanning for available seats

    # seats left = all seats minus the taken ones, so the count and the seat map can never disagree
    @property
    def available_seats(self) -> int:
        return self.total_seats - len(self._taken)

    def _label(self, index) -> str:
        row = index // self.seats_per_row
        seat = index % self.seats_per_row + 1
        return f"{_row_name(row)}{seat}"

    # (P:B) seat number for a seat name, refuses names that do not exist like z99 or A0
    def _index(self, label) -> int:
            match = re.fullmatch(r"([A-Z]+)(\d+)", label.strip().upper()) if isinstance(label, str) else None
            if match is None:
                raise ValueError(f"Seat {label} is not a valid seat name.")
            row = 0
            for letter in match.group(1):
                row = row * 26 + (ord(letter) - ord('A') + 1)
            row -= 1  # Convert to 0-based index
            try:
                column = int(match.group(2))
            except ValueError:
                raise ValueError(f"Seat {label} is not a valid seat name.")
            index = row * self.seats_per_row + column - 1
            if column < 1 or column > self.seats_per_row or index >= self.total_seats:
                raise ValueError(f"Seat {label} does not exist in this showtime.")
            return index
    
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

        #(P:B) this used to only lower a number, now it takes the first free seats and returns their names, the lowest free
        #seat is always found fast so 10000 bookings stay quick
        assigned = []
        index = self._scan_from
        while len(assigned) < count:
            if index not in self._taken:
                self._taken.add(index)
                assigned.append(self._label(index))
            index += 1
        self._scan_from = index  # Update the scan start point for next time
        return assigned

    def reserve_seat_labels(self, labels):
        if not isinstance(labels, (list, tuple)) or len(labels) == 0:
            raise ValueError("chose at least one seat")
        indexes = []
        for label in labels:
            index = self._index(label)
            if index in indexes:
                raise ValueError(f"Seat {self._label(index)} is duplicated in the request.")
            if index in self._taken:
                raise ValueError(f"Seat {self._label(index)} is already taken.")
            indexes.append(index)
            self._taken.update(indexes)
            return [self._label(i) for i in indexes]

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
                self._taken.discard(index)
                self._scan_from = min(self._scan_from, index)  # Update scan start point if necessary

    def is_seat_taken(self, label) -> bool:
        return self._index(label) in self._taken
    
    def get_taken_seats(self):    
        return [self._label(i) for i in sorted(self._taken)]

    def get_free_seats(self):
        return [self._label(i) for i in range(self.total_seats) if i not in self._taken]

    #(P:B) the seat map for the screen, a list of rows and each seat says if it is taken (FR4)
    def get_seat_map(self):
        rows = []
        for start in range(0, self.total_seats, self.seats_per_row):
            end = min(start + self.seats_per_row, self.total_seats)
            rows.append([{"seat": self._label(i), "taken": i in self._taken} for i in range(start, end)])
        return rows

class Booking:
    #(P:B) added ticket_type (adult, child, senior) for the price (FR7) and seats for the seat names (FR5), the old 4 values still work
    def __init__(self, booking_id: int, customer_id: int, showtime: Showtime, ticket_count: int, ticket_type: str = "adult", seats=None):
        self.booking_id = booking_id
        self.customer_id = customer_id
        self.showtime = showtime
        self.ticket_count = ticket_count
        self.ticket_type = ticket_type
        self.seats = list(seats) if seats else []
        self.total_cost = self.calculate_cost()
        self.status = "Confirmed"
    #(P:B) changed: the price now comes from PricingFactory by ticket type instead of a fixed 12.50, the import is inside the method so models and factories do not import each other in a loop, and it works from the GUI folder too
    def calculate_cost(self) -> float:
        try:
            from factories import PricingFactory
        except ImportError:
            from src.factories import PricingFactory
        return round(self.ticket_count * PricingFactory.get_price(self.ticket_type), 2)
        # Example pricing logic: $12.50 per ticket
        return self.ticket_count * 12.50

    def get_confirmation(self) -> str:
        return f"Booking #{self.booking_id}: {self.ticket_count} ticket(s) for {self.showtime.movie.title} on {self.showtime.date} at {self.showtime.time}."

    #(P:B) added: the seat names as text for the screen, like A1, A2
    def get_seat_text(self) -> str:
        return ", ".join(self.seats) if self.seats else "No seats assigned"
 
    #(P:B) added: cancels the booking and gives its seats back (FR9), a booking cannot be cancelled twice
    def cancel(self):
        if self.status == "Cancelled":
            raise ValueError("Booking is already cancelled.")
        self.showtime.release_seats(self.seats)
        self.status = "Cancelled"

    
