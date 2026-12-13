package lab.delivery;

import java.time.DayOfWeek;
import java.time.LocalDate;
import org.springframework.stereotype.Component;

@Component
class DeliveryCalendar {
    LocalDate estimate(LocalDate shipDate, int businessDays) {
        LocalDate deliveryDate = shipDate;
        int remaining = businessDays;
        while (remaining > 0) {
            deliveryDate = deliveryDate.plusDays(1);
            DayOfWeek day = deliveryDate.getDayOfWeek();
            if (day != DayOfWeek.SATURDAY && day != DayOfWeek.SUNDAY) {
                remaining--;
            }
        }
        return deliveryDate;
    }
}
