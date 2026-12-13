package lab.bookings;

import java.time.LocalTime;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class BookingController {
    private final BookingRepository repository;

    BookingController(BookingRepository repository) {
        this.repository = repository;
    }

    @GetMapping("/rooms/{room}/availability")
    Availability availability(@PathVariable String room, @RequestParam LocalTime start,
                              @RequestParam LocalTime end) {
        if (!start.isBefore(end)) {
            throw new IllegalArgumentException("start must precede end");
        }
        boolean available = repository.findByRoom(room).stream()
                .noneMatch(booking -> booking.overlaps(start, end));
        return new Availability(available);
    }

    record Availability(boolean available) {}
}
