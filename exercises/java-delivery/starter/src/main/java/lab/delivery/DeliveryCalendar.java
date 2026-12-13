package lab.delivery;

import java.time.LocalDate;
import org.springframework.stereotype.Component;

@Component
class DeliveryCalendar {
    LocalDate estimate(LocalDate shipDate, int businessDays) {
        return shipDate.plusDays(businessDays);
    }
}
