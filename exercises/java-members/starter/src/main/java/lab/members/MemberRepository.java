package lab.members;

import java.util.List;
import org.springframework.stereotype.Repository;

@Repository
class MemberRepository {
    private final List<Member> members = List.of(
            new Member(1, "platform", "Avery Chen", "Engineer", "spring"),
            new Member(2, "support", "Reese Patel", "Analyst", "summer"),
            new Member(3, "platform", "Sam Rivera", "Designer", "autumn"));

    List<Member> findByTeam(String team) {
        return members.stream().filter(member -> member.team().equals(team)).toList();
    }
}
