package lab.members;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.json.JsonCompareMode;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
class MemberApiTest {
    @Autowired MockMvc mvc;

    @Test
    void directoryMatchesApprovedResponseSchema() throws Exception {
        mvc.perform(get("/teams/platform/members"))
                .andExpect(status().isOk())
                .andExpect(content().json("""
                    [
                      {"id": 1, "displayName": "Avery Chen", "role": "Engineer"},
                      {"id": 3, "displayName": "Sam Rivera", "role": "Designer"}
                    ]
                    """, JsonCompareMode.STRICT));
    }

    @Test
    void teamWithoutMembersReturnsAnEmptyArray() throws Exception {
        mvc.perform(get("/teams/empty/members"))
                .andExpect(status().isOk())
                .andExpect(content().json("[]", JsonCompareMode.STRICT));
    }
}
