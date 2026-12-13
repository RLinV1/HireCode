package lab.delivery;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.TestExecutionListeners;
import org.springframework.test.context.support.DependencyInjectionTestExecutionListener;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@TestExecutionListeners(DependencyInjectionTestExecutionListener.class)
class DeliveryApiTest {
    @Autowired MockMvc mvc;

    @ParameterizedTest
    @CsvSource({
        "2026-01-08, 1, 2026-01-09",
        "2026-01-09, 1, 2026-01-12",
        "2026-01-10, 1, 2026-01-12",
        "2026-01-11, 1, 2026-01-12",
        "2026-01-08, 7, 2026-01-19",
        "2026-01-09, 0, 2026-01-09",
        "2026-01-10, 0, 2026-01-10"
    })
    void returnsExpectedDeliveryDate(String shipDate, String businessDays, String expected) throws Exception {
        mvc.perform(estimate(shipDate, businessDays))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.deliveryDate").value(expected));
    }

    @ParameterizedTest
    @CsvSource({
        "invalid, 1",
        "2026-01-09, -1",
        "2026-01-09, 1.5"
    })
    void rejectsInvalidEstimateRequests(String shipDate, String businessDays) throws Exception {
        mvc.perform(estimate(shipDate, businessDays))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error").value("invalid_request"));
    }

    private MockHttpServletRequestBuilder estimate(String shipDate, String businessDays) {
        return get("/delivery/estimate").param("shipDate", shipDate).param("businessDays", businessDays);
    }
}
