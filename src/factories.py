# src/factories.py
try:
    from .models import Booking, Showtime
except ImportError:
    from models import Booking, Showtime

class BookingFactory:
    @staticmethod
    def create_booking(booking_id: int, customer_id: int, showtime: Showtime, ticket_count: int) -> Booking:
        """
        Factory method to instantiate a Booking object after verifying seat availability.
        """
        #(P:B) any non whole, zero, and/or negative numbers should be rejected
        if isinstance(ticket_count, bool) or not isinstance(ticket_count,int):
            raise TypeError("Ticket count must be a whole number.")
        if ticket_count < 1:
            raise ValueError("Ticket count must be a positive integer.")
        
        if showtime.get_availability() < ticket_count:
            raise ValueError("Not enough available seats for this showtime.")
        
        # Deduct seats upon successful creation
        showtime.update_seats(ticket_count)
        
        # Return the newly instantiated Booking object
        return Booking(booking_id, customer_id, showtime, ticket_count)
