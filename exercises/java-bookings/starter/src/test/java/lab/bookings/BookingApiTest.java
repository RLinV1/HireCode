package lab.bookings;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
class BookingApiTest {
    @Autowired MockMvc mvc;

    @Test
    void adjacentIntervalsAreAvailable() throws Exception {
        expectAvailability("09:30", "10:00", true);
        expectAvailability("11:00", "11:30", true);
    }

    @Test
    void overlappingIntervalsAreUnavailable() throws Exception {
        expectAvailability("09:30", "10:30", false);
        expectAvailability("10:15", "10:45", false);
        expectAvailability("10:30", "11:30", false);
        expectAvailability("09:30", "11:30", false);
        expectAvailability("10:00", "11:00", false);
    }

    @Test
    void roomsHaveIndependentSchedules() throws Exception {
        mvc.perform(get("/rooms/birch/availability").param("start", "10:00").param("end", "11:00"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.available").value(true));
    }

    @Test
    void invalidIntervalsReturnBadRequest() throws Exception {
        for (String end : new String[]{"10:00", "09:45", "invalid"}) {
            mvc.perform(get("/rooms/cedar/availability").param("start", "10:00").param("end", end))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.error").value("invalid_request"));
        }
    }

    private void expectAvailability(String start, String end, boolean available) throws Exception {
        mvc.perform(get("/rooms/cedar/availability").param("start", start).param("end", end))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.available").value(available));
    }
}
