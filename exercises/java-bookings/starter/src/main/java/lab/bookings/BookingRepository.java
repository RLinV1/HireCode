package lab.bookings;

import java.time.LocalTime;
import java.util.List;
import org.springframework.stereotype.Repository;

@Repository
class BookingRepository {
    private final List<Booking> bookings = List.of(
            new Booking("cedar", LocalTime.of(10, 0), LocalTime.of(11, 0)),
            new Booking("birch", LocalTime.of(13, 0), LocalTime.of(14, 0)));

    List<Booking> findByRoom(String room) {
        return bookings.stream().filter(booking -> booking.room().equals(room)).toList();
    }
}
