package lab.members;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
class MemberController {
    private final MemberRepository repository;

    MemberController(MemberRepository repository) {
        this.repository = repository;
    }

    @GetMapping("/teams/{team}/members")
    List<MemberResponse> members(@PathVariable String team) {
        return repository.findByTeam(team).stream()
                .map(member -> new MemberResponse(member.id(), member.displayName(), member.role()))
                .toList();
    }

    record MemberResponse(long id, String displayName, String role) {}
}
