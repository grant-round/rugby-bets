from rvf.services.names import TeamAliasResolver


def test_team_alias_resolver_fuzzy():
    resolver = TeamAliasResolver()
    canonical = resolver.normalize("Bristol Bears", candidates=["Bristol", "Bath", "Saracens"])
    assert canonical in {"Bristol", "Bristol Bears"}