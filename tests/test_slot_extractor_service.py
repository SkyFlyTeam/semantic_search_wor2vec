from datetime import date

import pytest

from models import Filters, ProcessedQuery
from services.slot_extractor_service import SlotExtractorService


def make_query(tokens=(), dates=(), raw_text=None):
    return ProcessedQuery(
        raw_text=raw_text if raw_text is not None else " ".join(tokens),
        tokens=list(tokens),
        dates=list(dates),
    )


@pytest.fixture(scope="module")
def extractor():
    return SlotExtractorService()


def test_execute_returns_filters(extractor):
    assert isinstance(extractor.execute(make_query(["vegetação"])), Filters)


@pytest.mark.parametrize("tokens, expected", [
    (["vegetação"], ["vegetação"]),
    (["vegetações"], ["vegetação"]),
    (["água"], ["água"]),
    (["águas"], ["água"]),
    (["solo"], ["solo exposto"]),
    (["solos"], ["solo exposto"]),
    (["solo", "exposto"], ["solo exposto"]),
    (["solos", "expostos"], ["solo exposto"]),
])
def test_execute_extracts_categories(extractor, tokens, expected):
    assert extractor.execute(make_query(tokens)).categories == expected


def test_execute_matches_the_longest_category_first(extractor):
    result = extractor.execute(make_query(["vegetação", "solo", "exposto"]))

    assert result.categories == ["vegetação", "solo exposto"]


def test_execute_extracts_two_categories(extractor):
    result = extractor.execute(make_query(["vegetação", "solo", "exposto", "água"]))

    assert result.categories == ["vegetação", "solo exposto", "água"]


def test_execute_deduplicates_categories(extractor):
    result = extractor.execute(make_query(["água", "água"]))

    assert result.categories == ["água"]


@pytest.mark.parametrize("tokens, expected", [
    (["drone"], ["drone"]),
    (["drones"], ["drone"]),
    (["satélite"], ["satélite"]),
    (["satélites"], ["satélite"]),
    (["aéreo"], ["aéreo"]),
    (["aérea"], ["aéreo"]),
    (["aéreos"], ["aéreo"]),
    (["aéreas"], ["aéreo"]),
])
def test_execute_extracts_origins(extractor, tokens, expected):
    assert extractor.execute(make_query(tokens)).origins == expected


def test_execute_extracts_two_origins_and_deduplicates(extractor):
    result = extractor.execute(make_query(["drone", "satélite", "drone"]))

    assert result.origins == ["drone", "satélite"]


def test_execute_is_case_insensitive(extractor):
    result = extractor.execute(make_query(["VEGETAÇÃO", "DRONE"]))

    assert result.categories == ["vegetação"]
    assert result.origins == ["drone"]


def test_execute_extracts_date_and_year(extractor):
    result = extractor.execute(
        make_query(
            ["imagens", "vegetação"],
            dates=[date(2024, 3, 5)],
            raw_text="imagens de vegetação em 05/03/2024",
        )
    )

    assert result.dates == [date(2024, 3, 5)]
    assert result.years == [2024]


def test_execute_extracts_standalone_year_from_raw_text(extractor):
    result = extractor.execute(make_query(["imagens"], raw_text="imagens de 2024"))

    assert result.dates == []
    assert result.years == [2024]


def test_execute_extracts_multiple_years(extractor):
    result = extractor.execute(make_query([], raw_text="imagens de 2023 e 2024"))

    assert result.years == [2023, 2024]


def test_execute_keeps_all_dates_and_derives_years(extractor):
    dates = [date(2024, 3, 5), date(2023, 11, 12)]

    result = extractor.execute(make_query([], dates=dates, raw_text="05/03/2024 e 12/11/2023"))

    assert result.dates == dates
    assert result.years == [2024, 2023]


def test_execute_combines_years_from_dates_and_raw_text(extractor):
    result = extractor.execute(
        make_query([], dates=[date(2023, 1, 1)], raw_text="imagens de 2024 e 01/01/2023")
    )

    assert result.years == [2023, 2024]


def test_execute_does_not_match_short_or_out_of_range_numbers(extractor):
    result = extractor.execute(make_query([], raw_text="imagens de 24 e 1800"))

    assert result.years == []


def test_execute_combines_category_origin_date_and_year(extractor):
    result = extractor.execute(
        make_query(
            ["vegetação", "drone"],
            dates=[date(2024, 3, 5)],
            raw_text="vegetação por drone em 05/03/2024",
        )
    )

    assert result.categories == ["vegetação"]
    assert result.origins == ["drone"]
    assert result.dates == [date(2024, 3, 5)]
    assert result.years == [2024]


def test_execute_ignores_unknown_tokens(extractor):
    result = extractor.execute(make_query(["imagens", "catálogo", "casa"]))

    assert result.categories == []
    assert result.origins == []


def test_execute_returns_empty_filters_when_nothing_matches(extractor):
    result = extractor.execute(make_query(["quantas", "imagens", "casa"]))

    assert result == Filters()


def test_execute_handles_empty_query(extractor):
    result = extractor.execute(ProcessedQuery(raw_text="", tokens=[], dates=[]))

    assert result == Filters()


def test_execute_does_not_mutate_the_query(extractor):
    dates = [date(2024, 3, 5)]
    tokens = ["Vegetação", "drone"]
    query = ProcessedQuery(
        raw_text="Vegetação por drone em 05/03/2024",
        tokens=tokens,
        dates=dates,
    )

    extractor.execute(query)

    assert query.tokens == ["Vegetação", "drone"]
    assert query.dates == [date(2024, 3, 5)]


def test_execute_copies_the_dates_list(extractor):
    dates = [date(2024, 3, 5)]

    result = extractor.execute(make_query([], dates=dates))

    assert result.dates == dates
    assert result.dates is not dates


def test_execute_uses_custom_vocabularies():
    extractor = SlotExtractorService(
        categories={"floresta": "vegetação"},
        origins={"uav": "drone"},
    )

    result = extractor.execute(make_query(["floresta", "uav"]))

    assert result.categories == ["vegetação"]
    assert result.origins == ["drone"]


def test_execute_normalizes_custom_vocabulary_keys():
    extractor = SlotExtractorService(categories={"FLORESTA": "vegetação"})

    result = extractor.execute(make_query(["floresta"]))

    assert result.categories == ["vegetação"]


def test_execute_accepts_empty_custom_vocabularies():
    extractor = SlotExtractorService(categories={}, origins={})

    result = extractor.execute(make_query(["vegetação", "drone"]))

    assert result.categories == []
    assert result.origins == []
