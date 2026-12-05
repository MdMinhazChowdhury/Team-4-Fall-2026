# src/factories.py
from models import Booking, Showtime

class BookingFactory:
    @staticmethod
    #(P:B) added ticket_type (FR7) and seats (FR5), the old 4 values still work and give an adult ticket with seats picked automatically
    def create_booking(booking_id: int, customer_id: int, showtime: Showtime, ticket_count: int, ticket_type: str = "adult", seats=None) -> Booking:
        """
        Factory method to instantiate a Booking object after verifying seat availability.
        """
        #(P:B) any non whole, zero, and/or negative numbers should be rejected
        if isinstance(ticket_count, bool) or not isinstance(ticket_count,int):
            raise TypeError("Ticket count must be a whole number.")
        if ticket_count < 1:
            raise ValueError("Ticket count must be a positive integer.")

        #(P:B) added: an onknown ticket type should be rejected before any seats are taken
        ticket_type = PricingFactory.normalize_type(ticket_type)

        #(P:B)  if the customer picked seats, the number of seats has to match the tickets, and the showtime checks that every seat exists and is free
        if seats is not None:
            if not isinstance(seats, (list,tuple)) or len(seats) != ticket_count:
                raise ValueError("Number of seats must match the ticket count.")
            chosen = showtime.reserve_seats_labels(seats)
        else:
            if showtime.get_availability() < ticket_count:
                raise ValueError("Not enough available seats for this showtime.")
            # after a successful booking, the showtime will automatically assign seats to the booking
            chosen = showtime.update_seats(ticket_count)

        #(P:B) if making a booking fails after seats were taken, the seats are given back so nothing is lost.  This is done by the Booking class, which will call showtime.release_seats() if the booking fails to be created
        try:
            return Booking(booking_id, customer_id, showtime, ticket_count, ticket_type, chosen or [])
        except Exception:
            if chosen:
                showtime.release_seats(chosen)
            raise

class PricingFactory:
     _pricing = {
        "adult": 12.00,
        "child": 8.00,
        "senior": 10.00 
        }
    @staticmethod
    def normalize_type(ticket_type) -> str:
        key = ticket_type.strip().lower() if isinstance(ticker_type, str) else None
        if key not in PricingFactory._pricing:
            raise ValueError(f"Unknown ticket type: {ticket_type}")
        return key
    @staticmethod
    def get_price(ticket_type: str) -> float:
        return PricingFactory._prices[PricingFactory.normalize_type(ticket_type)]
    @staticmethod
    def get_prices() -> dict:
        return dict(PricingFactory._prices)

    #(P:B) adds a new ticket type or changes a price, the price has to be a real number greater than zero
    @staticmethod
    def register(ticket_type, price) -> None:
        if not isinstance(ticket_type, str) or not ticket_type.strip():
            raise ValueError("Ticket type can not be empty")
        if not isinstance(price, bool) or not isinstance(price, (int, float)) or price != price or price in (float("inf"), float("-inf")) or price <= 0:
            raise ValueError("Price must be a real number greater than zero.")
        PricingFactory._pricing[ticket_type.strip().lower()] = float(price)
        
        if showtime.get_availability() < ticket_count:
            raise ValueError("Not enough available seats for this showtime.")
        
        # Deduct seats upon successful creation
        showtime.update_seats(ticket_count)
        
        # Return the newly instantiated Booking object
        return Booking(booking_id, customer_id, showtime, ticket_count)