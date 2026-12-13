package lab.delivery;

import java.time.LocalDate;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class DeliveryController {
    private final DeliveryCalendar calendar;

    DeliveryController(DeliveryCalendar calendar) {
        this.calendar = calendar;
    }

    @GetMapping("/delivery/estimate")
    Estimate estimate(@RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate shipDate,
                      @RequestParam int businessDays) {
        if (businessDays < 0) {
            throw new IllegalArgumentException("businessDays must be nonnegative");
        }
        return new Estimate(calendar.estimate(shipDate, businessDays));
    }

    record Estimate(LocalDate deliveryDate) {}
}
