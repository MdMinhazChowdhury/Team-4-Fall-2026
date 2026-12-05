import math

try:
    from .models import Booking, Showtime
except ImportError:
    from models import Booking, Showtime


class BookingFactory:
    @staticmethod
    def create_booking(
        booking_id: int,
        customer_id: int,
        showtime: Showtime,
        ticket_count: int,
        ticket_type: str = "adult",
        seats=None,
    ) -> Booking:
        if isinstance(ticket_count, bool) or not isinstance(ticket_count, int):
            raise TypeError("Ticket count must be a whole number.")
        if ticket_count < 1:
            raise ValueError("Ticket count must be a positive integer.")

        normalized_type = PricingFactory.normalize_type(ticket_type)
        if seats is not None:
            if not isinstance(seats, (list, tuple)) or len(seats) != ticket_count:
                raise ValueError("Number of seats must match the ticket count.")
            chosen = showtime.reserve_seat_labels(seats)
        else:
            if showtime.get_availability() < ticket_count:
                raise ValueError("Not enough available seats for this showtime.")
            chosen = showtime.update_seats(ticket_count)

        try:
            return Booking(
                booking_id,
                customer_id,
                showtime,
                ticket_count,
                normalized_type,
                chosen or [],
            )
        except Exception:
            if chosen and hasattr(showtime, "release_seats"):
                showtime.release_seats(chosen)
            raise


class PricingFactory:
    _pricing = {
        "adult": 12.50,
        "child": 8.00,
        "senior": 10.00,
    }

    @staticmethod
    def normalize_type(ticket_type: str) -> str:
        key = ticket_type.strip().lower() if isinstance(ticket_type, str) else None
        if key not in PricingFactory._pricing:
            raise ValueError(f"Unknown ticket type: {ticket_type}")
        return key

    @staticmethod
    def get_price(ticket_type: str) -> float:
        return PricingFactory._pricing[PricingFactory.normalize_type(ticket_type)]

    @staticmethod
    def get_pricing() -> dict:
        return dict(PricingFactory._pricing)

    @staticmethod
    def register(ticket_type, price) -> None:
        if not isinstance(ticket_type, str) or not ticket_type.strip():
            raise ValueError("Ticket type cannot be empty.")
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            raise ValueError("Price must be a real number greater than zero.")
        try:
            numeric_price = float(price)
        except OverflowError as error:
            raise ValueError(
                "Price must be a real number greater than zero."
            ) from error
        if not math.isfinite(numeric_price) or numeric_price <= 0:
            raise ValueError("Price must be a real number greater than zero.")
        PricingFactory._pricing[ticket_type.strip().lower()] = numeric_price
